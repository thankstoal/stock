import json
import os
from collections import Counter
from datetime import datetime

def get_month_from_key(date_key):
    """날짜 키에서 연월 추출 (예: 'd25_01_17' -> '2025-01')"""
    parts = date_key.split('_')
    year = f"20{parts[0][1:]}"  # d25 -> 2025
    month = parts[1]
    return f"{year}-{month}"

def load_data(filepath):
    """데이터 로드"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_rolling_top5(data, window_months=3):
    """
    롤링 윈도우 방식으로 각 월 말 기준 과거 N개월의 탑 5 종목 추출

    Args:
        data: 주식 데이터 딕셔너리
        window_months: 윈도우 크기 (기본 3개월)

    Returns:
        월별 탑 5 종목 딕셔너리
    """
    # 날짜키를 연월별로 그룹화
    monthly_data = {}
    for date_key, stocks in data.items():
        month = get_month_from_key(date_key)
        if month not in monthly_data:
            monthly_data[month] = []
        monthly_data[month].extend(stocks)

    # 월 정렬
    sorted_months = sorted(monthly_data.keys())

    # 각 월 기준으로 과거 window_months 개월 분석
    results = {}

    for i, current_month in enumerate(sorted_months):
        # 현재 월 포함 과거 window_months 개월 데이터 수집
        start_idx = max(0, i - window_months + 1)
        window_period = sorted_months[start_idx:i+1]

        # window_months만큼의 데이터가 없으면 건너뛰기
        if len(window_period) < window_months:
            continue

        # 해당 기간의 모든 종목 수집
        window_stocks = []
        for month in window_period:
            window_stocks.extend(monthly_data[month])

        # 빈도수 계산
        stock_counts = Counter(window_stocks)
        top3 = stock_counts.most_common(3)

        results[current_month] = {
            'period': f"{window_period[0]} ~ {window_period[-1]}",
            'months_count': len(window_period),
            'top3': top3
        }

    return results

def print_results(results):
    """결과 출력"""
    print("=" * 80)
    print("월별 롤링 3개월 기준 탑 3 종목 분석")
    print("=" * 80)
    print()

    for month, data in results.items():
        print(f"📅 {month} 기준")
        print(f"   분석 기간: {data['period']} ({data['months_count']}개월)")
        print(f"   탑 3 종목:")

        for rank, (stock, count) in enumerate(data['top3'], 1):
            print(f"      {rank}. {stock}: {count}회")
        print()

def main():
    # 데이터 로드
    data_path = 'data/mirae_asset_weekly_data.json'
    data = load_data(data_path)

    # 롤링 3개월 분석
    results = get_rolling_top5(data, window_months=3)

    # 결과 출력
    print_results(results)

    # JSON으로 저장 (선택사항)
    output_dir = 'results'
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'rolling_top3_results.json')

    with open(output_path, 'w', encoding='utf-8') as f:
        # top3를 직렬화 가능한 형태로 변환
        serializable_results = {}
        for month, data in results.items():
            serializable_results[month] = {
                'period': data['period'],
                'months_count': data['months_count'],
                'top3': [{'stock': stock, 'count': count} for stock, count in data['top3']]
            }
        json.dump(serializable_results, f, ensure_ascii=False, indent=2)

    print(f"✅ 결과가 {output_path}에 저장되었습니다.")

if __name__ == "__main__":
    main()
