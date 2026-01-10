"""
적립식 매수 시뮬레이션 및 시각화
DCA (Dollar Cost Averaging) Simulator
"""

import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import os


def fetch_stock_data(ticker, start_date, end_date=None):
    """
    주식 데이터 가져오기

    Args:
        ticker: 종목 코드 (예: '005930.KS' 삼성전자)
        start_date: 시작일 (YYYY-MM-DD)
        end_date: 종료일 (YYYY-MM-DD), None이면 오늘까지

    Returns:
        DataFrame: 주식 데이터
    """
    if end_date is None:
        end_date = datetime.now().strftime('%Y-%m-%d')

    print(f"📥 {ticker} 데이터 가져오는 중... ({start_date} ~ {end_date})")
    stock = yf.Ticker(ticker)
    df = stock.history(start=start_date, end=end_date)

    if df.empty:
        raise ValueError(f"데이터를 가져올 수 없습니다. 종목 코드를 확인하세요: {ticker}")

    print(f"✓ {len(df)}개의 거래일 데이터 로드 완료")
    return df


def simulate_dca(df, investment_amount=100000):
    """
    적립식 매수 시뮬레이션

    Args:
        df: 주식 데이터 DataFrame
        investment_amount: 매회 투자 금액 (기본 10만원)

    Returns:
        DataFrame: 시뮬레이션 결과 (누적 투자금, 보유 주식수, 평가액, 수익률 등)
    """
    results = []
    total_shares = 0  # 보유 주식 수
    total_invested = 0  # 총 투자금

    for idx, row in df.iterrows():
        close_price = row['Close']

        # 매수 실행
        shares_bought = investment_amount / close_price
        total_shares += shares_bought
        total_invested += investment_amount

        # 현재 평가액
        current_value = total_shares * close_price

        # 수익률 계산
        profit = current_value - total_invested
        profit_rate = (profit / total_invested) * 100 if total_invested > 0 else 0

        results.append({
            'date': idx,
            'close_price': close_price,
            'shares_bought': shares_bought,
            'total_shares': total_shares,
            'total_invested': total_invested,
            'current_value': current_value,
            'profit': profit,
            'profit_rate': profit_rate
        })

    return pd.DataFrame(results)


def create_visualization(df, results, ticker, stock_name, investment_amount):
    """
    인터랙티브 시각화 생성

    Args:
        df: 원본 주식 데이터
        results: 시뮬레이션 결과
        ticker: 종목 코드
        stock_name: 종목명
        investment_amount: 투자 금액
    """
    # dual y-axis를 위한 figure 생성
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # 투자 기간 계산 (각 시점마다)
    results['days_invested'] = range(1, len(results) + 1)

    # 1. 종가 라인 (primary y-axis)
    fig.add_trace(
        go.Scatter(
            x=results['date'],
            y=results['close_price'],
            mode='lines',
            name='종가',
            line=dict(color='blue', width=2),
            hoverinfo='skip'  # 호버 정보 표시 안 함
        ),
        secondary_y=False
    )

    # 2. 수익률 라인 (secondary y-axis)
    fig.add_trace(
        go.Scatter(
            x=results['date'],
            y=results['profit_rate'],
            mode='lines',
            name='수익률',
            line=dict(color='green', width=2.5),
            fill='tozeroy',
            fillcolor='rgba(0, 255, 0, 0.1)',
            customdata=results[['days_invested', 'close_price', 'total_invested', 'profit']],
            hovertemplate=(
                '<b>종가:</b> ₩%{customdata[1]:,.0f}<br>'
                '<b>투자기간:</b> %{customdata[0]}일<br>'
                '<b>수익률:</b> %{y:.2f}%<br>'
                '<b>투자금:</b> ₩%{customdata[2]:,.0f}<br>'
                '<b>수익:</b> ₩%{customdata[3]:,.0f}<br>'
                '<extra></extra>'
            )
        ),
        secondary_y=True
    )

    # 3. 3개월마다 최고 수익률 지점 표시
    import pandas as pd
    start_date = results.iloc[0]['date']
    end_date = results.iloc[-1]['date']

    # 3개월 구간별로 최고점 찾기
    peak_dates = []
    peak_values = []
    peak_texts = []

    current_start = start_date
    while current_start <= end_date:
        current_end = current_start + pd.DateOffset(months=3)

        # 해당 구간의 데이터 필터링
        mask = (results['date'] >= current_start) & (results['date'] < current_end)
        segment_data = results[mask]

        if not segment_data.empty:
            # 구간 내 최고 수익률 찾기
            max_idx = segment_data['profit_rate'].idxmax()
            max_row = results.loc[max_idx]

            peak_dates.append(max_row['date'])
            peak_values.append(max_row['profit_rate'])
            peak_texts.append(f"{max_row['profit_rate']:.2f}%")

        current_start = current_end

    # 3개월 구간별 피크 표시
    fig.add_trace(
        go.Scatter(
            x=peak_dates,
            y=peak_values,
            mode='markers+text',
            name='구간별 피크',
            marker=dict(color='red', size=10, symbol='triangle-up'),
            text=peak_texts,
            textposition='top center',
            textfont=dict(size=10, color='red'),
            showlegend=False,
            hoverinfo='skip'
        ),
        secondary_y=True
    )

    # 최종 결과 정보
    final_result = results.iloc[-1]
    start_date_obj = results.iloc[0]['date']
    end_date_obj = results.iloc[-1]['date']
    total_days = (end_date_obj - start_date_obj).days + 1  # 시작일 포함
    start_date = start_date_obj.strftime('%Y-%m-%d')
    end_date = end_date_obj.strftime('%Y-%m-%d')

    annotation_text = (
        f"<b>최종 결과</b><br>"
        f"종목: {stock_name} ({ticker})<br>"
        f"투자 기간: {total_days}일<br>"
        f"시작일: {start_date}<br>"
        f"종료일: {end_date}<br>"
        f"총 투자금: ₩{final_result['total_invested']:,.0f}<br>"
        f"평가액: ₩{final_result['current_value']:,.0f}<br>"
        f"수익: ₩{final_result['profit']:,.0f}<br>"
        f"수익률: {final_result['profit_rate']:.2f}%<br>"
        f"보유 주식: {final_result['total_shares']:.4f}주"
    )

    # 레이아웃 설정
    fig.update_layout(
        title=f"{stock_name} ({ticker}) 적립식 매수 시뮬레이션 (1회 투자금: ₩{investment_amount:,})",
        height=600,
        showlegend=True,
        hovermode='x unified',
        font=dict(family="Malgun Gothic, Arial"),
        plot_bgcolor='white',  # 그래프 영역 배경색
        paper_bgcolor='white',  # 전체 배경색
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        annotations=[
            dict(
                text=annotation_text,
                xref="paper", yref="paper",
                x=0.02, y=0.98,
                xanchor='left', yanchor='top',
                showarrow=False,
                bordercolor="black",
                borderwidth=1,
                borderpad=10,
                bgcolor="rgba(255, 255, 255, 0.9)",
                font=dict(size=11)
            )
        ]
    )

    # x축, y축 라벨 설정
    fig.update_xaxes(title_text="날짜")
    fig.update_yaxes(title_text="금액 (₩)", secondary_y=False)
    fig.update_yaxes(
        title_text="수익률 (%)",
        secondary_y=True,
        dtick=10,  # 10% 간격으로 눈금 표시
        gridcolor='lightgray',
        showgrid=True
    )

    # 0% 기준선 추가 (secondary y-axis)
    fig.add_hline(y=0, line_dash="dash", line_color="gray", line_width=1, secondary_y=True)

    # 3개월마다 세로 구분선 추가
    import pandas as pd
    start_date = results.iloc[0]['date']
    end_date = results.iloc[-1]['date']

    # 3개월 간격으로 날짜 생성
    current_date = start_date
    while current_date <= end_date:
        # 3개월 후 날짜 계산
        current_date = current_date + pd.DateOffset(months=3)
        if current_date <= end_date:
            fig.add_vline(
                x=current_date,
                line_dash="dot",
                line_color="lightgray",
                line_width=1,
                opacity=0.5
            )

    return fig


def main():
    """메인 실행 함수"""
    print("=" * 80)
    print("적립식 매수 시뮬레이션")
    print("=" * 80)
    print()

    # 사용자 입력
    ticker = input("종목 코드를 입력하세요 (예: 005930.KS): ").strip()
    stock_name = input("종목명을 입력하세요 (예: 삼성전자): ").strip()
    start_date = input("시작일을 입력하세요 (YYYY-MM-DD): ").strip()
    investment_str = input("1회 투자 금액을 입력하세요 (기본: 100000원): ").strip()

    investment_amount = int(investment_str) if investment_str else 100000

    print()

    try:
        # 데이터 가져오기
        df = fetch_stock_data(ticker, start_date)

        # 시뮬레이션 실행
        print(f"💰 적립식 매수 시뮬레이션 실행 중... (1회 투자금: ₩{investment_amount:,})")
        results = simulate_dca(df, investment_amount)

        # 결과 출력
        final = results.iloc[-1]
        start_date_obj = results.iloc[0]['date']
        end_date_obj = results.iloc[-1]['date']
        actual_days = (end_date_obj - start_date_obj).days + 1

        print(f"\n📊 시뮬레이션 결과:")
        print(f"  - 종목: {stock_name} ({ticker})")
        print(f"  - 투자 기간: {actual_days}일 (거래일: {len(results)}일)")
        print(f"  - 총 투자금: ₩{final['total_invested']:,.0f}")
        print(f"  - 현재 평가액: ₩{final['current_value']:,.0f}")
        print(f"  - 수익: ₩{final['profit']:,.0f}")
        print(f"  - 수익률: {final['profit_rate']:.2f}%")
        print(f"  - 보유 주식: {final['total_shares']:.4f}주")

        # 시각화 생성
        print(f"\n📈 시각화 생성 중...")
        fig = create_visualization(df, results, ticker, stock_name, investment_amount)

        # 파일 저장
        output_dir = 'results'
        os.makedirs(output_dir, exist_ok=True)

        # 파일명: dca_날짜_티커_종목명
        ticker_clean = ticker.replace('.', '')
        # 종목명에서 특수문자 제거 (파일명에 안전하게)
        stock_name_clean = stock_name.replace(' ', '_').replace('/', '_').replace('\\', '_').replace(',', '').replace('.', '')
        filename = f"dca_{start_date.replace('-', '')}_{ticker_clean}_{stock_name_clean}.html"
        output_path = os.path.join(output_dir, filename)

        fig.write_html(output_path)

        print(f"\n✅ 완료!")
        print(f"  - 저장 위치: {output_path}")
        print(f"\n브라우저에서 HTML 파일을 열어서 확인하세요!")

    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        print("\n도움말:")
        print("  - 한국 주식: 종목코드.KS (예: 005930.KS)")
        print("  - 코스닥: 종목코드.KQ (예: 035720.KQ)")
        print("  - 미국 주식: 티커 (예: AAPL, TSLA)")


if __name__ == "__main__":
    main()
