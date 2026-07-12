
# 공공 API(JSON)에서 비동기 데이터 수집 / 
# Pydantic으로 스키마 검증 → CSV·Parquet 저장 / 
# pytest로 수집·변환 함수 테스트 / 
# Ruff 정리 후 Git 커밋

import asyncio
import httpx
import pandas as pd
from pydantic import BaseModel

# pip install httpx
# pip install pandas
# pip install pydantic
# pip install pyarrow

class WeatherResult(BaseModel):
    city_name: str # int로 하면 에러 
    degrees: float | str
    local_time: str

# 2. 비동기 수집 함수 (데이터 수집 및 검증)
async def fetch_city_data(client: httpx.AsyncClient, city: dict):
    weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={city['lat']}&longitude={city['lon']}&current_weather=true"
    # https://api.open-meteo.com/v1/forecast?latitude=37.5665&longitude=126.9780&current_weather=true 서울 
    

    time_url = f"https://timeapi.io/api/time/current/zone?timeZone={city['tz']}"
    # https://timeapi.io/api/time/current/zone?timeZone=Asia/Seoul
    
    try:
        w_req = client.get(weather_url, timeout=5.0)
        t_req = client.get(time_url, timeout=5.0)
        w_res, t_res = await asyncio.gather(w_req, t_req)
        print('w_res:',w_res)
        print()

        print('t_res:',t_res)
        print()

        print(' w_res.json():',  w_res.json())
        
        # 데이터 파싱
        temp = w_res.json().get("current_weather", {}).get("temperature", "알 수 없음")
    
        print('temp:', temp)

        t_data = t_res.json()
        print('t_data t_res.json():', t_data)
        print()

        local_time = f"{t_data.get('date', '')} {t_data.get('time', '')}"
        print('local_time:', local_time)
        print()

        # 스키마 검증 및 반환
        result = WeatherResult(city_name=city['name'], degrees=temp, local_time=local_time)
        print('result:')
        print(result)

        print('result.model_dump():')
        print(result.model_dump())

        return result.model_dump()

    except Exception as e:
        return {"city_name": city['name'], "degrees": "에러", "local_time": str(e)}

async def main():
    cities = [
        {"name": "서울", "lat": 37.5665, "lon": 126.9780, "tz": "Asia/Seoul"},
        {"name": "도쿄", "lat": 35.6762, "lon": 139.6503, "tz": "Asia/Tokyo"},
        {"name": "뉴욕", "lat": 40.7128, "lon": -74.0060, "tz": "America/New_York"},
        {"name": "런던", "lat": 51.5074, "lon": -0.1278, "tz": "Europe/London"}
    ]
    
    async with httpx.AsyncClient() as client:
        tasks = [fetch_city_data(client, city) for city in cities]
        print('tasks:', tasks) # coroutine 객체 4개 
        print()
        results = await asyncio.gather(*tasks) 
    

        print('results:')
        print(results)

        # 3. CSV 및 Parquet 저장
        df = pd.DataFrame(results)
        print('df:\n')
        print(df)
        print()

        df.to_csv("weather_data.csv", index=False, encoding="utf-8-sig")
        df_csv = pd.read_csv("weather_data.csv", encoding="utf-8-sig")
        print("데이터 저장 완료: weather_data.csv, weather_data.parquet")

        # 2. 결과 출력
        print('df_csv:\n')
        print(df_csv)
        print()

        df.to_parquet("weather_data.parquet")
        df_parquet = pd.read_parquet("weather_data.parquet", columns=["city_name", "degrees"])
        print('df_parquet:\n')
        print(df_parquet)
        print()
    

if __name__ == "__main__":
    asyncio.run(main())

