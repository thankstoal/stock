import os
import re
import subprocess

# results 폴더의 모든 dca 파일 찾기
results_dir = 'results'
dca_files = [f for f in os.listdir(results_dir) if f.startswith('dca_') and f.endswith('.html')]

# 파일명에서 정보 추출
for filename in sorted(dca_files):
    # dca_20250401_005930KS_삼성전자.html 형식
    match = re.match(r'dca_(\d{8})_([^_]+)_(.+)\.html', filename)
    if match:
        date_str = match.group(1)  # 20250401
        ticker_code = match.group(2)  # 005930KS
        stock_name = match.group(3)  # 삼성전자

        # 날짜 형식 변환: 20250401 -> 2025-04-01
        formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"

        # 티커 형식 변환: 005930KS -> 005930.KS
        if ticker_code.endswith('KS'):
            ticker = ticker_code[:-2] + '.KS'
        elif ticker_code.endswith('KQ'):
            ticker = ticker_code[:-2] + '.KQ'
        else:
            ticker = ticker_code

        print(f"업데이트 중: {stock_name} ({ticker}) - {formatted_date}")

        # dca_simulator.py 실행
        input_data = f"{ticker}\n{stock_name}\n{formatted_date}\n1000000\n"

        try:
            result = subprocess.run(
                ['python3', 'src/dca_simulator.py'],
                input=input_data,
                text=True,
                capture_output=True,
                timeout=60
            )
            if result.returncode == 0:
                print(f"✓ 완료: {filename}")
            else:
                print(f"✗ 오류: {filename}")
                print(result.stderr)
        except subprocess.TimeoutExpired:
            print(f"✗ 타임아웃: {filename}")
        except Exception as e:
            print(f"✗ 예외: {filename} - {e}")

        print()

print("=" * 80)
print("모든 DCA 파일 업데이트 완료!")
