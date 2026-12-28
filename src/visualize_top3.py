import json
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from collections import defaultdict

def load_results(filepath):
    """분석 결과 로드"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def create_monthly_bar_charts(results):
    """월별 탑 3 종목 바 차트 생성"""
    months = list(results.keys())
    n_months = len(months)

    # 서브플롯 레이아웃 계산 (3열)
    cols = 3
    rows = (n_months + cols - 1) // cols

    fig = make_subplots(
        rows=rows, cols=cols,
        subplot_titles=[f"{month}<br><sub>{results[month]['period']}</sub>"
                       for month in months],
        vertical_spacing=0.12,
        horizontal_spacing=0.1
    )

    for idx, month in enumerate(months):
        row = idx // cols + 1
        col = idx % cols + 1

        top3 = results[month]['top3']
        stocks = [item['stock'] for item in top3]
        counts = [item['count'] for item in top3]

        # 색상 그라데이션
        colors = px.colors.sequential.Blues_r[:len(stocks)]

        fig.add_trace(
            go.Bar(
                y=stocks[::-1],  # 역순으로 표시 (1위가 위로)
                x=counts[::-1],
                orientation='h',
                marker=dict(color=colors[::-1]),
                text=counts[::-1],
                textposition='auto',
                showlegend=False,
                hovertemplate='<b>%{y}</b><br>빈도: %{x}회<extra></extra>'
            ),
            row=row, col=col
        )

        # y축 설정
        fig.update_yaxes(title_text="", row=row, col=col)
        fig.update_xaxes(title_text="빈도", row=row, col=col, range=[0, max(counts) + 1])

    fig.update_layout(
        title_text="월별 롤링 3개월 탑 3 종목 분석",
        height=300 * rows,
        showlegend=False,
        font=dict(family="Malgun Gothic, Arial", size=10)
    )

    return fig

def create_trend_line_chart(results):
    """주요 종목들의 시간별 추이 라인 차트"""
    # 모든 종목의 월별 빈도 수집
    stock_freq = defaultdict(dict)
    months = sorted(results.keys())

    for month in months:
        for item in results[month]['top3']:
            stock = item['stock']
            count = item['count']
            stock_freq[stock][month] = count

    # 전체 기간 중 한 번이라도 탑 3에 들어간 종목들
    all_stocks = list(stock_freq.keys())

    # 각 종목의 총 빈도 합계 계산
    total_freq = {stock: sum(stock_freq[stock].values()) for stock in all_stocks}

    # 상위 15개 종목만 선택
    top_stocks = sorted(total_freq.items(), key=lambda x: x[1], reverse=True)[:15]
    top_stock_names = [stock for stock, _ in top_stocks]

    # 데이터프레임 생성
    data = []
    for stock in top_stock_names:
        for month in months:
            count = stock_freq[stock].get(month, 0)
            data.append({
                'month': month,
                'stock': stock,
                'count': count
            })

    df = pd.DataFrame(data)

    # 라인 차트 생성
    fig = px.line(
        df,
        x='month',
        y='count',
        color='stock',
        markers=True,
        title='주요 종목 빈도 추이 (상위 15개)',
        labels={'month': '기준월', 'count': '빈도', 'stock': '종목'},
        hover_data={'month': True, 'stock': True, 'count': True}
    )

    fig.update_layout(
        hovermode='x unified',
        height=600,
        font=dict(family="Malgun Gothic, Arial"),
        xaxis_title="기준월",
        yaxis_title="빈도 (회)",
        legend_title="종목"
    )

    fig.update_traces(
        hovertemplate='<b>%{fullData.name}</b><br>빈도: %{y}회<extra></extra>'
    )

    return fig

def create_heatmap(results, window_months):
    """월별 탑 3 종목 히트맵"""
    # 모든 종목의 월별 빈도 및 평균 순위 수집
    stock_data = defaultdict(dict)

    # 최근 12개월만 선택 (내림차순 정렬 후 12개 선택, 다시 오름차순)
    all_months = sorted(results.keys(), reverse=True)[:12]
    months = sorted(all_months)

    # 월을 숫자 형식으로 변환 (예: '2025-03' -> '3월')
    month_labels = [f"{int(month[5:])}월" for month in months]

    for month in months:
        for item in results[month]['top3']:
            stock = item['stock']
            count = item['count']
            avg_rank = item.get('avg_rank', 0)
            stock_data[stock][month] = (count, avg_rank)

    # 데이터 생성
    data = []  # 빈도수
    avg_rank_data = []  # 평균 순위
    all_stocks = sorted(stock_data.keys())

    for stock in all_stocks:
        row = []
        rank_row = []
        for month in months:
            if month in stock_data[stock]:
                count, avg_rank = stock_data[stock][month]
                row.append(count)
                rank_row.append(avg_rank)
            else:
                row.append(0)
                rank_row.append(0)
        data.append(row)
        avg_rank_data.append(rank_row)

    # 히트맵 생성
    fig = go.Figure(data=go.Heatmap(
        z=data,
        x=month_labels,
        y=all_stocks,
        colorscale='YlOrRd',
        customdata=avg_rank_data,
        hovertemplate='종목: %{y}<br>기준월: %{x}<br>빈도: %{z}회<br>평균 순위: %{customdata:.1f}<extra></extra>',
        colorbar=dict(title="빈도")
    ))

    fig.update_layout(
        title=f'월별 종목 빈도 히트맵 (탑 3 진입 종목 전체)<br><sub>※ 각 월은 해당 월 포함 과거 {window_months}개월 데이터 기준</sub>',
        xaxis_title='기준월',
        yaxis_title='종목',
        height=max(600, len(all_stocks) * 15),
        font=dict(family="Malgun Gothic, Arial")
    )

    return fig

def create_animated_bar_chart(results):
    """월별 탑 3 종목 애니메이션 바 차트"""
    months = sorted(results.keys())

    # 데이터 준비
    frames_data = []
    for month in months:
        top3 = results[month]['top3']
        stocks = [item['stock'] for item in top3]
        counts = [item['count'] for item in top3]

        frames_data.append({
            'month': month,
            'stocks': stocks[::-1],  # 역순
            'counts': counts[::-1],
            'period': results[month]['period']
        })

    # 초기 프레임
    initial = frames_data[0]

    fig = go.Figure(
        data=[go.Bar(
            y=initial['stocks'],
            x=initial['counts'],
            orientation='h',
            marker=dict(color=px.colors.sequential.Plasma_r),
            text=initial['counts'],
            textposition='auto'
        )],
        layout=go.Layout(
            title=f"월별 롤링 3개월 탑 3 종목<br><sub>{initial['period']}</sub>",
            xaxis=dict(range=[0, 10], title="빈도"),
            yaxis=dict(title="종목"),
            font=dict(family="Malgun Gothic, Arial", size=12),
            height=500
        )
    )

    # 애니메이션 프레임 생성
    frames = []
    for frame_data in frames_data:
        frames.append(go.Frame(
            data=[go.Bar(
                y=frame_data['stocks'],
                x=frame_data['counts'],
                orientation='h',
                marker=dict(color=px.colors.sequential.Plasma_r),
                text=frame_data['counts'],
                textposition='auto'
            )],
            layout=go.Layout(
                title=f"월별 롤링 3개월 탑 3 종목 - {frame_data['month']}<br><sub>{frame_data['period']}</sub>",
            ),
            name=frame_data['month']
        ))

    fig.frames = frames

    # 재생 버튼 추가
    fig.update_layout(
        updatemenus=[{
            'type': 'buttons',
            'showactive': False,
            'buttons': [
                {
                    'label': '▶ 재생',
                    'method': 'animate',
                    'args': [None, {
                        'frame': {'duration': 1000, 'redraw': True},
                        'fromcurrent': True,
                        'transition': {'duration': 300}
                    }]
                },
                {
                    'label': '⏸ 정지',
                    'method': 'animate',
                    'args': [[None], {
                        'frame': {'duration': 0, 'redraw': False},
                        'mode': 'immediate',
                        'transition': {'duration': 0}
                    }]
                }
            ],
            'x': 0.1,
            'y': 1.15
        }],
        sliders=[{
            'active': 0,
            'steps': [
                {
                    'args': [[f.name], {
                        'frame': {'duration': 0, 'redraw': True},
                        'mode': 'immediate',
                        'transition': {'duration': 0}
                    }],
                    'label': f.name,
                    'method': 'animate'
                }
                for f in frames
            ],
            'x': 0.1,
            'len': 0.85,
            'y': 0,
        }]
    )

    return fig

def main():
    # 결과 로드 (2개월, 3개월 결과 모두 포함)
    all_results = load_results('results/rolling_top3_results.json')

    print("📊 히트맵 생성 중...")

    # 2개월 히트맵 생성
    results_2m = all_results.get('2months', {})
    if results_2m:
        fig_2m = create_heatmap(results_2m, 2)
        fig_2m.write_html('results/top3_heatmap_2m.html')
        print("  - 2개월 기준 히트맵 생성 완료")

    # 3개월 히트맵 생성
    results_3m = all_results.get('3months', {})
    if results_3m:
        fig_3m = create_heatmap(results_3m, 3)
        fig_3m.write_html('results/top3_heatmap_3m.html')
        print("  - 3개월 기준 히트맵 생성 완료")

    print("\n✅ 히트맵 생성 완료!")
    print("\n생성된 파일:")
    print("  - results/top3_heatmap_2m.html (2개월 기준)")
    print("  - results/top3_heatmap_3m.html (3개월 기준)")
    print("\n브라우저에서 HTML 파일을 열어서 확인하세요!")

if __name__ == "__main__":
    main()
