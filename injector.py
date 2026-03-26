#!/usr/bin/env python3
"""
injector.py - 랜덤 센서 데이터를 생성하여 MySQL sensor_db에 주입하는 스크립트
Generates random sensor data (temperature, humidity, pressure, light) and injects into MySQL.
"""

import pymysql
import random
import time
import datetime
import argparse
import signal
import sys

# ─── DB 연결 설정 ───────────────────────────────────────────
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "sensor_user",
    "password": "sensor123",
    "database": "sensor_db",
    "charset": "utf8mb4",
}

# ─── 센서 목록 ──────────────────────────────────────────────
SENSORS = [
    {"id": "SENS-001", "name": "Room A Sensor"},
    {"id": "SENS-002", "name": "Room B Sensor"},
    {"id": "SENS-003", "name": "Outdoor Sensor"},
    {"id": "SENS-004", "name": "Server Room Sensor"},
    {"id": "SENS-005", "name": "Warehouse Sensor"},
]

# ─── 센서별 정상 범위 ────────────────────────────────────────
SENSOR_RANGES = {
    "SENS-001": {"temp": (20.0, 28.0), "hum": (40.0, 65.0), "press": (1010.0, 1020.0), "light": (100, 500)},
    "SENS-002": {"temp": (18.0, 26.0), "hum": (45.0, 70.0), "press": (1009.0, 1018.0), "light": (50,  300)},
    "SENS-003": {"temp": (5.0,  35.0), "hum": (60.0, 90.0), "press": (1005.0, 1025.0), "light": (0,  1000)},
    "SENS-004": {"temp": (15.0, 22.0), "hum": (30.0, 50.0), "press": (1010.0, 1015.0), "light": (200, 600)},
    "SENS-005": {"temp": (10.0, 30.0), "hum": (35.0, 75.0), "press": (1008.0, 1022.0), "light": (10,  400)},
}

# 이상 상태 임계값
ALERT_THRESHOLDS = {
    "temp_high": 30.0,
    "temp_low":  5.0,
    "hum_high":  85.0,
    "hum_low":   20.0,
}

running = True


def signal_handler(sig, frame):
    global running
    print("\n[injector] 중지 신호 수신. 종료합니다...")
    running = False


def generate_sensor_reading(sensor_id: str) -> dict:
    """센서 ID에 맞는 난수 데이터를 생성한다."""
    r = SENSOR_RANGES[sensor_id]

    temperature = round(random.uniform(*r["temp"]), 2)
    humidity    = round(random.uniform(*r["hum"]),  2)
    pressure    = round(random.uniform(*r["press"]), 2)
    light       = random.randint(*r["light"])

    # 이상 상태 판별
    if (temperature > ALERT_THRESHOLDS["temp_high"] or
            temperature < ALERT_THRESHOLDS["temp_low"] or
            humidity    > ALERT_THRESHOLDS["hum_high"] or
            humidity    < ALERT_THRESHOLDS["hum_low"]):
        status = "ALERT"
    else:
        status = "OK"

    return {
        "temperature": temperature,
        "humidity":    humidity,
        "pressure":    pressure,
        "light":       light,
        "status":      status,
    }


def insert_readings(conn, readings: list[dict]):
    """생성된 데이터를 DB에 일괄 삽입한다."""
    sql = """
        INSERT INTO sensor_data
            (sensor_id, sensor_name, temperature, humidity, pressure, light, status)
        VALUES
            (%s, %s, %s, %s, %s, %s, %s)
    """
    with conn.cursor() as cur:
        rows = [
            (
                r["sensor_id"],
                r["sensor_name"],
                r["temperature"],
                r["humidity"],
                r["pressure"],
                r["light"],
                r["status"],
            )
            for r in readings
        ]
        cur.executemany(sql, rows)
    conn.commit()


def run(interval: float = 3.0, batch: int = 1):
    """메인 루프 – interval 초마다 batch 개의 레코드를 삽입한다."""
    signal.signal(signal.SIGINT,  signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    print(f"[injector] DB={DB_CONFIG['database']}  interval={interval}s  batch={batch}")
    print("[injector] Ctrl+C 로 중지\n")

    conn = pymysql.connect(**DB_CONFIG)
    total = 0

    try:
        while running:
            readings = []
            for _ in range(batch):
                sensor = random.choice(SENSORS)
                data   = generate_sensor_reading(sensor["id"])
                data["sensor_id"]   = sensor["id"]
                data["sensor_name"] = sensor["name"]
                readings.append(data)

            insert_readings(conn, readings)
            total += len(readings)

            now = datetime.datetime.now().strftime("%H:%M:%S")
            for r in readings:
                flag = "⚠ ALERT" if r["status"] == "ALERT" else "  OK   "
                print(
                    f"[{now}] {flag} | {r['sensor_id']} | "
                    f"T={r['temperature']:5.1f}°C  "
                    f"H={r['humidity']:5.1f}%  "
                    f"P={r['pressure']:7.2f}hPa  "
                    f"L={r['light']:4d}lux"
                )

            print(f"         → {total}건 누적 삽입\n")
            time.sleep(interval)

    finally:
        conn.close()
        print(f"[injector] 종료. 총 {total}건 삽입 완료.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MySQL Sensor Data Injector")
    parser.add_argument("-i", "--interval", type=float, default=3.0,
                        help="데이터 삽입 간격(초), 기본값 3")
    parser.add_argument("-b", "--batch",    type=int,   default=1,
                        help="1회 삽입 레코드 수, 기본값 1")
    args = parser.parse_args()

    run(interval=args.interval, batch=args.batch)
