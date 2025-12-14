import base64
import io
import numpy as np
import pandas as pd
from scipy import stats
import dash
from dash import dcc, html, dash_table, callback_context
from dash.dependencies import Input, Output, State
import plotly.express as px

# Заглушки для внешних подключений
def connect_to_db():
    # Заглушка для подключения к базе данных
    return "Функция подключения к базе данных не реализована."

def connect_to_google_sheets():
    # Заглушка для подключения к Google Sheets
    return "Функция подключения к Google Sheets не реализована."

def connect_to_aws():
    # Заглушка для подключения к AWS
    return "Функция подключения к AWS не реализована."

# Функция для разбора загруженного файла CSV
def parse_contents(contents, filename):
    content_type, content_string = contents.split(',')
    decoded = base64.b64decode(content_string)
    try:
        # Предполагается, что файл – CSV
        df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
    except Exception as e:
        print(e)
        return None
    return df

# Функции для проведения статистических тестов
def perform_t_test(data1, data2):
    t_stat, p_value = stats.ttest_ind(data1, data2, equal_var=False, nan_policy='omit')
    result = {
        'test': 't-test',
        't_statistic': t_stat,
        'p_value': p_value,
        'mean_group1': np.mean(data1),
        'mean_group2': np.mean(data2),
        'median_group1': np.median(data1),
        'median_group2': np.median(data2)
    }
    return result

def perform_mann_whitney(data1, data2):
    u_stat, p_value = stats.mannwhitneyu(data1, data2, alternative='two-sided')
    result = {
        'test': 'Mann-Whitney U',
        'u_statistic': u_stat,
        'p_value': p_value,
        'median_group1': np.median(data1),
        'median_group2': np.median(data2)
    }
    return result

def perform_bootstrap(data1, data2, n_boot=1000, ci=95):
    boot_diffs = []
    for _ in range(n_boot):
        sample1 = np.random.choice(data1, size=len(data1), replace=True)
        sample2 = np.random.choice(data2, size=len(data2), replace=True)
        boot_diffs.append(np.mean(sample2) - np.mean(sample1))
    lower = np.percentile(boot_diffs, (100 - ci) / 2)
    upper = np.percentile(boot_diffs, 100 - (100 - ci) / 2)
    result = {
        'test': 'Bootstrap',
        'mean_diff': np.mean(data2) - np.mean(data1),
        'ci_lower': lower,
        'ci_upper': upper,
    }
    return result

# Заглушка для Bayesian-анализа
def perform_bayesian_analysis(data1, data2):
    return {"test": "Bayesian", "message": "Bayesian анализ пока не реализован."}

# Запуск приложения Dash
app = dash.Dash(__name__)
app.title = "Платформа для A/B-тестирования"

app.layout = html.Div(style={'maxWidth': '900px', 'margin': 'auto', 'fontFamily': 'Arial, sans-serif'}, children=[
    html.H2("Платформа для проверки результатов A/B-экспериментов", style={'textAlign': 'center'}),
    
    # Загрузка файла
    dcc.Upload(
        id='upload-data',
        children=html.Div([
            'Перетащите файл CSV или ',
            html.A('выберите файл')
        ]),
        style={
            'width': '100%', 'height': '60px', 'lineHeight': '60px',
            'borderWidth': '1px', 'borderStyle': 'dashed',
            'borderRadius': '5px', 'textAlign': 'center', 'margin': '10px'
        },
        multiple=False
    ),
    html.Div(id='file-info', style={'color': 'red'}),
    
    # Хранение данных
    dcc.Store(id='stored-data'),
    
    # Отображение загруженных данных
    html.H4("Просмотр данных"),
    html.Div(id='output-data-upload'),
    
    html.Hr(),
    
    # Настройки A/B-теста
    html.Div([
        html.Label("Выберите колонку с группами (например, 'group')"),
        dcc.Input(id='group-column', type='text', placeholder="Введите название колонки с группами"),
    ], style={'marginBottom': '15px'}),
    html.Div([
        html.Label("Выберите колонку с метрикой (например, 'metric')"),
        dcc.Input(id='metric-column', type='text', placeholder="Введите название колонки с метрикой"),
    ], style={'marginBottom': '15px'}),
    html.Div([
        html.Label("Значение alpha (уровень значимости)"),
        dcc.Input(id='alpha', type='number', value=0.05, step=0.01)
    ], style={'marginBottom': '15px'}),
    html.Div([
        html.Label("Значение beta (при необходимости)"),
        dcc.Input(id='beta', type='number', value=0.2, step=0.01)
    ], style={'marginBottom': '15px'}),
    
    html.Div([
        html.Label("Выберите тип теста"),
        dcc.Dropdown(
            id='test-type',
            options=[
                {'label': 't-test', 'value': 't-test'},
                {'label': 'Mann–Whitney U', 'value': 'mannwhitney'},
                {'label': 'Bootstrap', 'value': 'bootstrap'},
                {'label': 'Bayesian (заглушка)', 'value': 'bayesian'}
            ],
            value='t-test',
            clearable=False
        )
    ], style={'marginBottom': '15px'}),
    
    html.Button('Запустить тест', id='run-test', n_clicks=0, style={'marginBottom': '15px'}),
    
    # Вывод результатов теста
    html.H4("Результаты теста"),
    html.Div(id='test-results'),
    
    html.Hr(),
    
    # Визуализация данных
    html.Div([
        html.Label("Выберите тип графика"),
        dcc.Dropdown(
            id='graph-type',
            options=[
                {'label': 'Boxplot', 'value': 'box'},
                {'label': 'Гистограмма', 'value': 'hist'}
            ],
            value='box',
            clearable=False
        )
    ], style={'marginBottom': '15px'}),
    dcc.Graph(id='graph-output')
])

# Callback для обработки загруженного файла и отображения таблицы
@app.callback(
    [Output('stored-data', 'data'),
     Output('output-data-upload', 'children'),
     Output('file-info', 'children')],
    [Input('upload-data', 'contents')],
    [State('upload-data', 'filename')]
)
def update_output(contents, filename):
    if contents is None:
        return None, None, ""
    df = parse_contents(contents, filename)
    if df is None:
        return None, None, "Ошибка загрузки файла."
    # Предварительная обработка: удаление дубликатов (если нужно)
    df = df.drop_duplicates()
    table = dash_table.DataTable(
        data=df.to_dict('records'),
        columns=[{"name": i, "id": i} for i in df.columns],
        page_size=5,
        style_table={'overflowX': 'auto'}
    )
    return df.to_json(date_format='iso', orient='split'), table, f"Файл {filename} успешно загружен."

# Callback для проведения выбранного теста
@app.callback(
    Output('test-results', 'children'),
    [Input('run-test', 'n_clicks')],
    [State('stored-data', 'data'),
     State('group-column', 'value'),
     State('metric-column', 'value'),
     State('test-type', 'value'),
     State('alpha', 'value')]
)
def run_stat_test(n_clicks, data_json, group_col, metric_col, test_type, alpha):
    if n_clicks == 0 or data_json is None:
        return ""
    df = pd.read_json(data_json, orient='split')
    if group_col not in df.columns or metric_col not in df.columns:
        return f"Проверьте, что указанные колонки ('{group_col}', '{metric_col}') присутствуют в данных."
    groups = df[group_col].unique()
    if len(groups) != 2:
        return "Для A/B-теста требуется ровно 2 группы."
    group1, group2 = groups[0], groups[1]
    data1 = df[df[group_col] == group1][metric_col].dropna().values
    data2 = df[df[group_col] == group2][metric_col].dropna().values
    
    if test_type == 't-test':
        res = perform_t_test(data1, data2)
        conclusion = "Статистически значимо" if res['p_value'] < alpha else "Не статистически значимо"
        result_text = (f"t-test: t-statistic = {res['t_statistic']:.3f}, p-value = {res['p_value']:.3f}.<br>"
                       f"Среднее: {group1}: {res['mean_group1']:.3f}, {group2}: {res['mean_group2']:.3f}.<br>"
                       f"Медиана: {group1}: {res['median_group1']:.3f}, {group2}: {res['median_group2']:.3f}.<br>"
                       f"Вывод: {conclusion}.")
    elif test_type == 'mannwhitney':
        res = perform_mann_whitney(data1, data2)
        conclusion = "Статистически значимо" if res['p_value'] < alpha else "Не статистически значимо"
        result_text = (f"Mann-Whitney U: U-statistic = {res['u_statistic']:.3f}, p-value = {res['p_value']:.3f}.<br>"
                       f"Медиана: {group1}: {res['median_group1']:.3f}, {group2}: {res['median_group2']:.3f}.<br>"
                       f"Вывод: {conclusion}.")
    elif test_type == 'bootstrap':
        res = perform_bootstrap(data1, data2, ci=100 - alpha * 100)
        result_text = (f"Bootstrap: разница средних = {res['mean_diff']:.3f}, "
                       f"доверительный интервал: [{res['ci_lower']:.3f}, {res['ci_upper']:.3f}].")
    elif test_type == 'bayesian':
        res = perform_bayesian_analysis(data1, data2)
        result_text = res.get("message")
    else:
        result_text = "Неизвестный тип теста."
    return html.Div([dcc.Markdown(result_text)])

# Callback для построения графика
@app.callback(
    Output('graph-output', 'figure'),
    [Input('stored-data', 'data'),
     Input('group-column', 'value'),
     Input('metric-column', 'value'),
     Input('graph-type', 'value')]
)
def update_graph(data_json, group_col, metric_col, graph_type):
    if data_json is None or not group_col or not metric_col:
        return {}
    df = pd.read_json(data_json, orient='split')
    if group_col not in df.columns or metric_col not in df.columns:
        return {}
    if graph_type == 'box':
        fig = px.box(df, x=group_col, y=metric_col, points="all", title="Boxplot")
    else:  # гистограмма
        fig = px.histogram(df, x=metric_col, color=group_col, barmode='overlay', opacity=0.75, title="Гистограмма")
    # Пример добавления опций масштабирования и логарифмической оси:
    fig.update_layout(xaxis_title=group_col, yaxis_title=metric_col)
    return fig

if __name__ == '__main__':
    app.run(debug=True)