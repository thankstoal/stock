# stock
my stock

## 주요 스크립트

### 1. 롤링 탑 3 종목 분석
```bash
uv run python src/rolling_top3_analysis.py
```
- 롤링 3개월 기준 탑 3 종목 분석
- 입력: `data/mirae_asset_weekly_data.json`
- 출력: `results/rolling_top3_results.json`

### 2. 히트맵 시각화
```bash
uv run python src/visualize_top3.py
```
- 월별 종목 빈도 히트맵 생성
- 입력: `results/rolling_top3_results.json`
- 출력: `results/top3_heatmap.html`

### 3. DCA 파일 일괄 업데이트
```bash
uv run python update_all_dca.py
```
- results 폴더의 모든 DCA 시뮬레이션 파일 재생성
- 기존 DCA 파일들을 최신 데이터로 업데이트
