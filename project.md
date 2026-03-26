# Sensor Realtime Monitoring System

MySQL(LAMP) + injector.py + Node-RED + Grafana 를 이용한 실시간 센서 데이터 모니터링 시스템

---

## 시스템 구성 요소

| 컴포넌트 | 역할 | 포트 |
|----------|------|------|
| **MySQL 8.0** (LAMP) | 센서 데이터 영구 저장소 | 3306 |
| **injector.py** | 난수 센서 데이터 생성 및 DB 삽입 | – |
| **Node-RED v4** | 시각적 플로우 기반 실시간 대시보드 | 1880 / UI: 1880/ui |
| **Grafana v11** | 시계열 데이터 분석 및 대시보드 | 3000 |
| **Apache2** (LAMP) | 웹 서버 | 80 |

---

## 동작 설명

### 1. injector.py – 난수 센서 데이터 생성
- 5개 센서(`SENS-001` ~ `SENS-005`)에 대해 랜덤 값 생성:
  - **온도** (Temperature, °C)
  - **습도** (Humidity, %)
  - **기압** (Pressure, hPa)
  - **조도** (Light, lux)
- 임계값 초과 시 `status = ALERT`, 정상 시 `status = OK`
- 기본 3초 간격으로 MySQL `sensor_db.sensor_data` 테이블에 INSERT
- `--interval`/`--batch` 인수로 삽입 간격·배치 크기 조정 가능

```bash
python3 injector.py              # 기본: 3초 간격, 1건
python3 injector.py -i 1 -b 5   # 1초 간격, 5건
```

### 2. Node-RED 실시간 대시보드
- 3초 Inject 타이머 → MySQL 쿼리(최신 10행 / 센서별 평균) → UI 위젯
- 대시보드 URL: `http://localhost:1880/ui`
- 플로우 편집기: `http://localhost:1880`

### 3. Grafana 실시간 대시보드
- 데이터소스: MySQL `sensor_db` (sensor_user / sensor123)
- 대시보드: **Sensor Realtime Monitor**
- 3초 자동 갱신, 시계열 그래프 + 게이지 + 테이블
- URL: `http://localhost:3000` (admin / admin123)

---

## 전체 시스템 플로우차트

```mermaid
flowchart TD
    subgraph Generator["🐍 injector.py"]
        A1[랜덤 센서값 생성\nTemp / Hum / Press / Light]
        A2{임계값 초과?}
        A3[status = ALERT]
        A4[status = OK]
        A1 --> A2
        A2 -- Yes --> A3
        A2 -- No  --> A4
    end

    subgraph LAMP["🗄️ LAMP Stack"]
        B1[(MySQL 8.0\nsensor_db\n.sensor_data)]
        B2[Apache2\nWeb Server]
    end

    subgraph NodeRED["🔴 Node-RED  :1880"]
        C1[Inject\n3s Timer]
        C2[MySQL Node\nSELECT latest 10]
        C3[MySQL Node\nSELECT avg per sensor]
        C4[Function\nFormat Table]
        C5[Function\nSplit for Charts]
        C6[UI Table\nLatest Readings]
        C7[UI Chart\nTemperature Bar]
        C8[UI Chart\nHumidity Bar]
        C1 --> C2 & C3
        C2 --> C4 --> C6
        C3 --> C5 --> C7 & C8
    end

    subgraph Grafana["📊 Grafana  :3000"]
        D1[MySQL Datasource]
        D2[Time-Series Panel\nTemperature]
        D3[Time-Series Panel\nHumidity]
        D4[Gauge\nAvg Temp]
        D5[Gauge\nAvg Hum]
        D6[Gauge\nAvg Pressure]
        D7[Stat\nTotal Records]
        D8[Stat\nALERT Count]
        D9[Table\nLatest 20 rows]
        D1 --> D2 & D3 & D4 & D5 & D6 & D7 & D8 & D9
    end

    A3 & A4 -->|INSERT every 3s| B1
    B1 -->|SELECT| C2 & C3
    B1 -->|MySQL Datasource| D1
    B2 -.->|serves| NodeRED
```

---

## 데이터베이스 스키마

```sql
CREATE TABLE sensor_data (
    id          INT            AUTO_INCREMENT PRIMARY KEY,
    sensor_id   VARCHAR(20)    NOT NULL,        -- SENS-001 ~ SENS-005
    sensor_name VARCHAR(50)    NOT NULL,
    temperature DECIMAL(5,2)   NOT NULL,        -- °C
    humidity    DECIMAL(5,2)   NOT NULL,        -- %
    pressure    DECIMAL(7,2)   NOT NULL,        -- hPa
    light       INT            NOT NULL,        -- lux
    status      VARCHAR(10)    NOT NULL DEFAULT 'OK',  -- OK | ALERT
    recorded_at TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_sensor_id   (sensor_id),
    INDEX idx_recorded_at (recorded_at)
);
```

---

## 센서 임계값 (ALERT 기준)

| 항목 | ALERT 조건 |
|------|-----------|
| Temperature | > 30°C  또는  < 5°C |
| Humidity    | > 85%   또는  < 20% |

---

## 파일 구조

```
project3/
├── injector.py           # 난수 센서 데이터 생성 및 MySQL 주입
├── setup_db.sql          # DB/테이블 초기화 스크립트
├── node-red-flows.json   # Node-RED 플로우 정의
├── node-red.service      # systemd 서비스 파일
├── grafana-dashboard.json # Grafana 대시보드 정의
└── project.md            # 프로젝트 설명 (현재 파일)
```

---

## 빠른 시작

```bash
# 1. DB 초기화 (최초 1회)
sudo mysql < setup_db.sql

# 2. 서비스 시작 확인
sudo systemctl status mysql grafana-server node-red

# 3. 데이터 주입 시작
python3 injector.py -i 3 -b 1

# 4. 대시보드 접속
# Node-RED : http://localhost:1880/ui
# Grafana  : http://localhost:3000  (admin / admin123)
```

---

## 시퀀스 다이어그램

```mermaid
sequenceDiagram
    participant I  as injector.py
    participant DB as MySQL sensor_db
    participant NR as Node-RED
    participant GF as Grafana

    loop Every 3 seconds
        I  ->> I  : 난수 생성 (temp/hum/press/light)
        I  ->> DB : INSERT sensor_data
        NR ->> DB : SELECT latest 10 rows
        DB -->> NR: rows[]
        NR ->> NR : Format → UI Dashboard
        GF ->> DB : SELECT (time-series query)
        DB -->> GF: rows[]
        GF ->> GF : Render panels (auto-refresh)
    end
```
