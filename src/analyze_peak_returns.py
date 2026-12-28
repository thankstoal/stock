"""
results 폴더의 DCA 파일 기반 기간별 최고 수익률 분석
"""

import pandas as pd
from datetime import datetime
from dateutil.relativedelta import relativedelta
import yfinance as yf
import os
import glob
import re
import json
import unicodedata


def parse_dca_filename(filename):
    """
    DCA 파일명에서 정보 추출

    Args:
        filename: dca_20250401_005930KS_삼성전자.html

    Returns:
        dict: {'start_date': '2025-04-01', 'ticker': '005930.KS', 'stock_name': '삼성전자'}
    """
    # macOS 파일명은 한글 자모가 분리(NFD)되어 있을 수 있어 NFC로 통일
    filename = unicodedata.normalize('NFC', filename)

    # 파일명 패턴: dca_YYYYMMDD_TICKER(KS|KQ)_종목명.html
    pattern = r'dca_(\d{8})_(\d+)(KS|KQ)_(.+)\.html'
    match = re.match(pattern, filename)

    if not match:
        return None

    date_str = match.group(1)
    ticker_code = match.group(2)
    market = match.group(3)
    stock_name = match.group(4)

    # 날짜 포맷 변환: 20250401 -> 2025-04-01
    start_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
    ticker = f"{ticker_code}.{market}"

    return {
        'start_date': start_date,
        'ticker': ticker,
        'stock_name': stock_name
    }


def get_base_month(start_date):
    """
    투자 시작일로부터 기준월 계산

    Args:
        start_date: '2025-04-01'

    Returns:
        '2025-03' (투자 시작일 이전 달)
    """
    date = datetime.strptime(start_date, '%Y-%m-%d')
    prev_month = date - relativedelta(months=1)
    return prev_month.strftime('%Y-%m')


def get_stock_stats(base_month, stock_name, top3_results):
    """
    기준월의 종목 통계 조회

    Args:
        base_month: '2025-03'
        stock_name: '삼성전자'
        top3_results: rolling_top3_results.json의 '3months' 데이터

    Returns:
        dict: {'count': 6, 'avg_rank': 5.5}
    """
    if base_month not in top3_results:
        return {'count': None, 'avg_rank': None}

    for item in top3_results[base_month]['top3']:
        if item['stock'] == stock_name:
            return {
                'count': item['count'],
                'avg_rank': item.get('avg_rank', None)
            }

    return {'count': None, 'avg_rank': None}


def simulate_dca_with_peaks(ticker, start_date, investment_amount=1000000, max_months=9):
    """
    DCA 시뮬레이션 및 기간별 최고 수익률 계산

    Args:
        ticker: 종목 코드
        start_date: 시작일 (YYYY-MM-DD)
        investment_amount: 매회 투자 금액
        max_months: 최대 분석 기간 (개월)

    Returns:
        dict: 3개월, 6개월, 9개월 내 최고 수익률
    """
    # 종료일 계산 (시작일로부터 max_months 후)
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    end_dt = start_dt + relativedelta(months=max_months)
    end_date = end_dt.strftime('%Y-%m-%d')

    # 주식 데이터 가져오기
    stock = yf.Ticker(ticker)
    df = stock.history(start=start_date, end=end_date)

    if df.empty:
        return None

    # DCA 시뮬레이션
    results = []
    total_shares = 0
    total_invested = 0

    for idx, row in df.iterrows():
        close_price = row['Close']
        shares_bought = investment_amount / close_price
        total_shares += shares_bought
        total_invested += investment_amount

        current_value = total_shares * close_price
        profit = current_value - total_invested
        profit_rate = (profit / total_invested) * 100 if total_invested > 0 else 0

        results.append({
            'date': idx,
            'profit_rate': profit_rate,
            'days_from_start': (idx - df.index[0]).days
        })

    results_df = pd.DataFrame(results)

    # 실제 데이터 기간 계산
    total_days = results_df['days_from_start'].max()

    # 기간별 최고 수익률 계산
    peak_returns = {}

    for months in [3, 6, 9]:
        days_limit = months * 30  # 대략적인 일수

        # 해당 기간이 아직 지나지 않았으면 None
        if total_days < days_limit:
            peak_returns[f'{months}개월'] = None
        else:
            period_data = results_df[results_df['days_from_start'] <= days_limit]

            if not period_data.empty:
                peak_returns[f'{months}개월'] = round(period_data['profit_rate'].max(), 2)
            else:
                peak_returns[f'{months}개월'] = None

    return peak_returns


def analyze_all():
    """전체 분석 실행"""
    print("=" * 80)
    print("DCA 파일 기반 기간별 최고 수익률 분석")
    print("=" * 80)
    print()

    # rolling_top3_results.json 로드 (3개월 롤링 기준 사용)
    with open('results/rolling_top3_results.json', 'r', encoding='utf-8') as f:
        top3_results = json.load(f)['3months']

    # results 폴더에서 DCA 파일 찾기 (old 폴더 제외)
    dca_files = glob.glob('results/dca_*.html')
    dca_files = [f for f in dca_files if 'old' not in f]

    print(f"📁 발견된 DCA 파일: {len(dca_files)}개")
    print()

    # 결과 저장용 리스트
    analysis_results = []

    # 각 DCA 파일 분석
    for filepath in sorted(dca_files):
        filename = os.path.basename(filepath)

        # 파일명에서 정보 추출
        info = parse_dca_filename(filename)
        if info is None:
            print(f"⚠️  파일명 파싱 실패: {filename}")
            continue

        start_date = info['start_date']
        ticker = info['ticker']
        stock_name = info['stock_name']

        # 기준월 계산
        base_month = get_base_month(start_date)

        # 종목 통계 조회 (등장횟수, 평균 순위)
        stats = get_stock_stats(base_month, stock_name, top3_results)

        print(f"📊 분석 중: {stock_name} ({ticker}) - 기준월: {base_month}, 시작: {start_date}")

        # DCA 시뮬레이션 및 피크 수익률 계산
        peak_returns = simulate_dca_with_peaks(ticker, start_date)

        if peak_returns is None:
            print(f"  ⚠️  데이터 없음")
            continue

        # 결과 저장
        analysis_results.append({
            '기준월': base_month[2:].replace('-', '.'),  # 2025-03 -> 25.03
            '종목명': stock_name,
            '투자시작일': start_date[2:].replace('-', '.'),  # 2025-04-01 -> 25.04.01
            '등장횟수': stats['count'],
            '평균순위': round(stats['avg_rank'], 1) if stats['avg_rank'] is not None else None,
            '3개월 내 최고 수익률': peak_returns.get('3개월'),
            '6개월 내 최고 수익률': peak_returns.get('6개월'),
            '9개월 내 최고 수익률': peak_returns.get('9개월')
        })

    print()

    # DataFrame 생성
    df = pd.DataFrame(analysis_results)

    # 정렬: 기준월 오름차순 → 등장횟수 내림차순 → 평균순위 오름차순
    df = df.sort_values(['기준월', '등장횟수', '평균순위'], ascending=[True, False, True])

    # 컬럼 순서 재정렬
    df = df[['기준월', '등장횟수', '평균순위', '종목명', '투자시작일',
             '3개월 내 최고 수익률', '6개월 내 최고 수익률', '9개월 내 최고 수익률']]

    # 파일 저장
    output_dir = 'results'
    os.makedirs(output_dir, exist_ok=True)

    # Excel 파일 저장
    xlsx_path = os.path.join(output_dir, 'peak_returns_analysis.xlsx')
    df.to_excel(xlsx_path, index=False, sheet_name='기간별 최고 수익률')

    # CSV 파일도 함께 저장
    csv_path = os.path.join(output_dir, 'peak_returns_analysis.csv')
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')

    print("=" * 80)
    print(f"✅ 분석 완료!")
    print(f"   Excel: {xlsx_path}")
    print(f"   CSV: {csv_path}")
    print(f"   총 {len(analysis_results)}개 종목 분석")
    print("=" * 80)

    # 미리보기 출력
    print("\n📊 결과 미리보기:")
    print(df.head(10).to_string(index=False))


if __name__ == "__main__":
    analyze_all()
