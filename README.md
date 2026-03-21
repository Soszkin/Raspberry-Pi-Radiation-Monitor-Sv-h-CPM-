# ☢️ Raspberry Pi Radiation Monitor (µSv/h & CPM)

System monitorowania promieniowania jonizującego (tła) w czasie rzeczywistym zlokalizowany w Warszawie (Kabaty). Projekt wykorzystuje Raspberry Pi do zliczania impulsów z licznika Geigera i przesyłania danych do chmury InfluxDB, z wizualizacją w profesjonalnym dashboardzie Grafana.

![Wykres](images/Chart.png)

## ⚙️ Architektura Systemu
* **Hardware:** Raspberry Pi + Gravity: Geiger Counter Module (SEN0463).
* **Baza Danych:** InfluxDB Cloud (Serverless).
* **Wizualizacja:** Grafana Cloud (Public Dashboard).
* **Język:** Python 3.8+.

## 🛠️ Kroki instalacji

### 1. Przygotowanie Raspberry Pi
1.  Zainstaluj **Raspberry Pi OS (64-bit)** używając [Raspberry Pi Imager](https://www.raspberrypi.com/software/).
2.  Skonfiguruj dostęp SSH i połącz się z siecią.
3.  Zaktualizuj system i zainstaluj biblioteki:
    ```bash
    sudo apt update && sudo apt upgrade -y
    sudo apt install python3-pip python3-rpi.gpio -y
    pip install influxdb-client python-dotenv
    ```
### 2. Instalacja InfluxDB na QNAP (Docker/Container Station)
Jeśli posiadasz serwer QNAP, możesz użyć go jako lokalnego archiwum danych (Local Mirror).

1. Przygotowanie Container Station
Otwórz Container Station na swoim QNAP.

Kliknij Explore i wyszukaj obraz influxdb. Wybierz oficjalny obraz (najlepiej wersję 2.x).

Kliknij Install, wybierz tryb Bridge lub Host (zalecany Bridge z mapowaniem portu 8086:8086).

2. Konfiguracja Wolumenów (Ważne!)
Aby dane nie zniknęły po restarcie kontenera, w ustawieniach Advanced Settings > Storage zmapuj folder na QNAP:

`/v2/influxdb/data` -> Twój folder na QNAP (np. `/share/Docker/influxdb/data`)

`/v2/influxdb/config` -> Twój folder na QNAP (np. `/share/Docker/influxdb/config`)

3. Połączenie lokalnego QNAP z InfluxDB Cloud
Aby Twoje dane z QNAP trafiały do chmury automatycznie, możesz wykorzystać funkcję Replication (dostępna w InfluxDB 2.x):

Zaloguj się do panelu InfluxDB na QNAP (`http://ip-qnap:8086`).

Przejdź do **Data** > **Replications**.

Kliknij + **Create Replication**:

**Name**: `Cloud-Mirror`

**Remote ID**: Musisz najpierw stworzyć "Remote Connection" używając danych ze swojego konta InfluxDB Cloud (URL i Token).

**Local Bucket**: `radiation` (Twój lokalny bucket na QNAP).

**Remote Bucket**: `radiation` (Twój bucket w chmurze).

Dzięki temu każdy pomiar zapisany na QNAP zostanie automatycznie "wypchnięty" do chmury, gdy tylko pojawi się połączenie z internetem.

### 3. Konfiguracja InfluxDB Cloud
1.  Załóż darmowe konto na [InfluxDB Cloud](https://www.influxdata.com/products/influxdb-cloud/).
2.  Stwórz **Bucket** o nazwie `radiation`.
3.  Wygeneruj **API Token** (All Access lub Read/Write) i skopiuj go wraz z **Organization ID** oraz **URL instancji**.

### 4. Konfiguracja Projektu (Bezpieczeństwo)
Projekt wykorzystuje plik `.env` do przechowywania danych dostępowych, aby nie publikować ich w kodzie źródłowym.
1.  Stwórz plik `.env` w głównym katalogu:
    ```bash
    touch .env
    ```
2.  Wpisz w nim swoje dane:
    ```env
    INFLUX_TOKEN=twoj_tajny_token
    INFLUX_ORG=twoja_organizacja
    INFLUX_URL=https://twoja-instancja.influxdata.io
    INFLUX_BUCKET=radiation
    ```
3.  Upewnij się, że plik `.gitignore` zawiera linię `.env`, aby nie wysłać haseł na GitHub.

![Wykres InfluxDB](images/InfluxDB.png)

## 🔄 Automatyczny start (Systemd)
Aby skrypt uruchamiał się automatycznie po każdym restarcie Raspberry Pi:

1.  Stwórz plik usługi:
    ```bash
    sudo nano /etc/systemd/system/radiation.service
    ```
2.  Wklej treść (zmień `username` na swoją nazwę użytkownika):
    ```ini
    [Unit]
    Description=Radiation Monitor Service
    After=network.target

    [Service]
    ExecStart=/usr/bin/python3 /home/username/radiation_monitor.py
    WorkingDirectory=/home/username
    StandardOutput=inherit
    StandardError=inherit
    Restart=always
    User=username

    [Install]
    WantedBy=multi-user.target
    ```
3.  Aktywuj usługę:
    ```bash
    sudo systemctl daemon-reload
    sudo systemctl enable radiation.service
    sudo systemctl start radiation.service
    ```

## 📊 Wizualizacja w Grafanie
Skonfiguruj źródło danych InfluxDB (SQL/Flight) i utwórz panele:
* **Stat Panel (Aktualna dawka):**
    * Query: `SELECT time, usvh FROM "radiation" ORDER BY time DESC LIMIT 1`
    * Unit: `suffix:µSv/h`, Decimals: `4`.
* **Time Series (Wykres 24h):**
    * Ustaw zakres na 24h w "Query Options" (`Relative time: 24h`).
    * Włącz "Time range picker" w ustawieniach Public Dashboard, aby pozwolić użytkownikom na zmianę skali czasu.

![Budowa wykresu Grafana](images/Grafana.png)

## 🔌 Hardware & Credits
Projekt bazuje na:
* **DFRobot Gravity: Geiger Counter Module** – [Dokumentacja techniczna (Wiki)](https://wiki.dfrobot.com/sen0463/#tech_specs).
    * Współczynnik konwersji: $1\ \mu\text{Sv/h} \approx 200 \text{ CPM}$.
* **Inspiracja:** [Build your own Geiger Counter with Raspberry Pi](https://billroth.net/2023/01/24/build-your-own-geiger-counter-with-raspberry-pi/) autorstwa Billa Rotha.

## 📈 Demo
Mój aktualny odczyt na żywo (Kabaty): https://msocha75.grafana.net/public-dashboards/44a4e6f2495d4533bd06e54599e5985e?from=now-24h&to=now&timezone=Europe%2FWarsaw

