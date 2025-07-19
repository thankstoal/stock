import pandas as pd
import json
from datetime import datetime


def format_date(date_str):
    """
    d25_05_09 형태를 25.05.09 형태로 변환
    """
    if date_str.startswith('d'):
        parts = date_str[1:].split('_')  # 'd' 제거하고 '_'로 분할
        return '.'.join(parts)
    return date_str


def calculate_weeks_since(end_date_str):
    """
    종료 날짜로부터 오늘까지 몇 주가 지났는지 계산
    end_date_str: d25_07_11 형태의 날짜 문자열
    """
    if end_date_str.startswith('d'):
        parts = end_date_str[1:].split('_')  # 'd' 제거하고 '_'로 분할
        year = 2000 + int(parts[0])  # 25 -> 2025
        month = int(parts[1])
        day = int(parts[2])
        
        end_date = datetime(year, month, day)
        today = datetime.today()
        
        days_diff = (today - end_date).days
        weeks_passed = days_diff // 7
        
        return weeks_passed
    return 0


def find_consecutive_streaks(data, min_weeks=4):
    """
    연속해서 min_weeks 이상 등장한 종목을 찾아서 반환
    최신순과 최다순을 동시에 고려하여 정렬
    """
    # 날짜순으로 정렬
    sorted_weeks = sorted(data.keys())
    
    # 각 종목의 연속 등장 정보 저장
    stock_streaks = {}
    
    # 모든 주차를 순회하며 연속 등장 확인
    for i, week in enumerate(sorted_weeks):
        for stock in data[week]:
            if stock not in stock_streaks:
                stock_streaks[stock] = []
            
            # 현재 연속 구간이 있는지 확인
            if stock_streaks[stock] and stock_streaks[stock][-1]['end_idx'] == i - 1:
                # 이전 구간 연장
                stock_streaks[stock][-1]['end_idx'] = i
                stock_streaks[stock][-1]['end_week'] = week
                stock_streaks[stock][-1]['length'] += 1
            else:
                # 새로운 구간 시작
                stock_streaks[stock].append({
                    'start_idx': i,
                    'end_idx': i,
                    'start_week': week,
                    'end_week': week,
                    'length': 1
                })
    
    # min_weeks 이상 연속 등장한 종목만 필터링하고 정보 정리
    result = []
    for stock, streaks in stock_streaks.items():
        # min_weeks 이상인 모든 연속 구간 필터링
        valid_streaks = [s for s in streaks if s['length'] >= min_weeks]
        
        if valid_streaks:
            # 가장 긴 연속 구간과 가장 최근 연속 구간 찾기
            max_streak = max(valid_streaks, key=lambda x: x['length'])
            most_recent_streak = valid_streaks[-1]
            
            # 모든 유효 구간 정보 저장
            all_streaks_info = []
            for s in valid_streaks:
                all_streaks_info.append({
                    'length': s['length'],
                    'period': f"{format_date(s['start_week'])}~{format_date(s['end_week'])}",
                    'weeks_since': calculate_weeks_since(s['end_week'])
                })
            
            result.append({
                'stock': stock,
                'all_streaks': all_streaks_info,
                'max_length': max_streak['length'],
                'recent_end': most_recent_streak['end_week']
            })
    
    # 최신순 우선, 그 다음 최다순으로 정렬
    result.sort(key=lambda x: (x['recent_end'], x['max_length']), reverse=True)
    
    return result


def find_most_frequent_stocks(data, min_appearances=7):
    """
    전체 데이터에서 가장 많이 등장한 종목을 찾아 정렬하여 반환
    """
    # 종목별 등장 횟수 계산
    stock_counts = {}
    
    for week, stocks in data.items():
        for stock in stocks:
            stock_counts[stock] = stock_counts.get(stock, 0) + 1
    
    # min_appearances 이상 등장한 종목만 필터링하고 정렬
    filtered_stocks = {stock: count for stock, count in stock_counts.items() if count >= min_appearances}
    sorted_stocks = sorted(filtered_stocks.items(), key=lambda x: x[1], reverse=True)
    
    return sorted_stocks


def lists_to_dataframe_with_streak(**kwargs):
    """
    여러 개의 리스트를 받아 하나의 DataFrame으로 변환하고,
    마지막 열의 종목이 앞 열들에서 몇 번 연속 등장했는지 카운트하는 함수.
    
    :param kwargs: 키워드 인자로 여러 개의 리스트를 받음 (변수명=리스트 형태)
    :return: pandas DataFrame
    """
    # 리스트를 데이터프레임으로 변환
    df = pd.DataFrame(dict(kwargs))

    # 마지막 열의 종목이 앞 열에서 연속적으로 등장한 횟수를 계산
    last_col = df.columns[-1]  # 마지막 컬럼명
    streaks = []
    
    for stock in df[last_col]:
        if pd.isna(stock):  # 결측값은 계산하지 않음
            streaks.append(None)
            continue

        count = 1
        for col in reversed(df.columns[:-1]):  # 마지막 컬럼을 제외한 나머지 열을 뒤에서부터 체크
            if stock in df[col].values:
                count += 1
            else:
                break  # 연속 등장하지 않으면 중단

        streaks.append(count)

    df["연속 등장 횟수"] = streaks
    return df


# JSON 파일에서 데이터 읽기
def load_data():
    with open('data/mirae_asset_weekly_data.json', 'r', encoding='utf-8') as f:
        return json.load(f)


def find_stocks_with_min_appearances(data, min_weeks=4, from_date=None, to_date=None, sort_by='recent'):
    """
    전체 데이터에서 최소 min_weeks 이상 등장한 종목을 찾아서 정렬하여 반환
    
    Args:
        data: 주차별 종목 데이터
        min_weeks: 최소 등장 주차 수
        from_date: 시작 날짜 (예: 'd25_03_01')
        to_date: 종료 날짜 (예: 'd25_07_18')
        sort_by: 정렬 기준 ('recent': 최신순, 'count': 등장횟수순)
    """
    # 기간 필터링
    filtered_data = data
    if from_date or to_date:
        filtered_data = {}
        for week, stocks in data.items():
            if from_date and week < from_date:
                continue
            if to_date and week > to_date:
                continue
            filtered_data[week] = stocks
    
    # 모든 종목과 등장 주차 정보 수집
    stock_appearances = {}
    
    for week, stocks in filtered_data.items():
        for stock in stocks:
            if stock not in stock_appearances:
                stock_appearances[stock] = []
            stock_appearances[stock].append(week)
    
    # min_weeks 이상 등장한 종목만 필터링
    filtered_stocks = {
        stock: weeks for stock, weeks in stock_appearances.items() 
        if len(weeks) >= min_weeks
    }
    
    # 정렬
    if sort_by == 'count':
        # 등장 횟수 순으로 정렬 (많은 순), 같은 경우 최신순
        sorted_stocks = sorted(
            filtered_stocks.items(), 
            key=lambda x: (len(x[1]), sorted(x[1])[-1]),
            reverse=True
        )
    else:  # 'recent' 또는 기본값
        # 최근 등장 주차 기준으로 정렬
        sorted_stocks = sorted(
            filtered_stocks.items(), 
            key=lambda x: sorted(x[1])[-1],
            reverse=True
        )
    
    return sorted_stocks


def main():
    # JSON 파일에서 데이터 로드
    data = load_data()
    
    # 기준일 출력
    today = datetime.today().strftime('%Y-%m-%d')
    print(f'기준일: {today}\n')
    
    # 연속 4주 이상 등장한 종목 찾기
    consecutive_stocks = find_consecutive_streaks(data, min_weeks=3)
    
    # 출력
    print('■ 연속 4주 이상 등장 종목 (최신순, 최다순)')
    for idx, item in enumerate(consecutive_stocks, 1):
        stock_name = item['stock']
        all_streaks = item['all_streaks']
        
        # 모든 연속 구간 정보를 문자열로 만들기
        streaks_str = []
        for s in all_streaks:
            weeks_str = f"w+{s['weeks_since']}" if s['weeks_since'] > 0 else "w+0"
            streaks_str.append(f"{s['length']}주 연속 {s['period']} {weeks_str}")
        
        # 출력
        print(f"{idx}. {stock_name}: {' / '.join(streaks_str)}")
    
    # 전체 데이터에서 7번 이상 등장한 종목 출력
    print('\n■ 전체 데이터에서 7번 이상 등장한 종목 (등장횟수순)')
    frequent_stocks = find_most_frequent_stocks(data, min_appearances=7)
    
    for idx, (stock, count) in enumerate(frequent_stocks, 1):
        print(f"{idx}. {stock} ({count}번 등장)")


if __name__ == "__main__":
    main()