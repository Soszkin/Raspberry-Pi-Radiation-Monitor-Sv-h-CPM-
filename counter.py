#
# By Bill Roth, modified for dual-write (Local & InfluxDB Cloud)
#

import time
import RPi.GPIO as GPIO
import datetime
from collections import deque
from influxdb_client import InfluxDBClient
from influxdb_client.client.write_api import SYNCHRONOUS
import requests  # Dodane dla Telegrama

counts = deque()
gPrint = True
usvh_factor = 1.0/151.0  # factor for J305: 1 click = 1/151 microsievert

# --- KONFIGURACJA TELEGRAMA ---
BOT_TOKEN = "YOURE_TOKEN"
CHAT_ID = "YOURE_CHAT_ID"
ALERT_THRESHOLD = 0.5   # Próg alarmowy w uSv/h
LAST_ALERT_TIME = 0     # Czas ostatniego wysłanego alertu
ALERT_COOLDOWN = 300    # Przerwa między alertami (5 min)

# --- KONFIGURACJA LOKALNA ---
local_url = "http://YOURE_IP:8086"
local_token = 'YOURE_TOKEN'
local_org = 'YOURE_ORG'
local_bucket = "YOURE_BUCKET"

# --- KONFIGURACJA CLOUD ---
cloud_url = "https://eu-central-1-1.aws.cloud2.influxdata.com" # Użyj swojego linku
cloud_token = "YOURE_TOKEN"
cloud_org = "YOURE_ORG"
cloud_bucket = "YOURE_BUCKET"

# Globalne obiekty klientów i API
gClientLocal = None
gWriteApiLocal = None
gClientCloud = None
gWriteApiCloud = None

def check_and_send_telegram(usvh):
    """Sprawdza próg i wysyła alert na Telegram"""
    global LAST_ALERT_TIME
    current_time = time.time()
    if usvh > ALERT_THRESHOLD:
        if current_time - LAST_ALERT_TIME > ALERT_COOLDOWN:
            url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
            payload = {
                "chat_id": CHAT_ID,
                "text": f"⚠️ ALARM PROMIENIOWANIA!\nPoziom: {usvh:.4f} uSv/h"
            }
            try:
                requests.post(url, data=payload)
                LAST_ALERT_TIME = current_time
                if gPrint:
                    print(">>> Alert Telegram wysłany!")
            except Exception as e:
                if gPrint:
                    print(f"Error sending Telegram alert: {e}")

def countme(channel):
    global counts, gPrint
    timestamp = datetime.datetime.now()
    counts.append(timestamp)
    return

def setup():
    global gClientLocal, gWriteApiLocal, gClientCloud, gWriteApiCloud, gPrint

    if gPrint:
        print("running setup")
    
    GPIO.setmode(GPIO.BOARD)
    GPIO.setup(16, GPIO.IN)
    GPIO.add_event_detect(16, GPIO.FALLING, callback=countme)

    # Inicjalizacja klienta lokalnego
    gClientLocal = InfluxDBClient(url=local_url, token=local_token, org=local_org)
    gWriteApiLocal = gClientLocal.write_api(write_options=SYNCHRONOUS)

    # Inicjalizacja klienta chmurowego
    gClientCloud = InfluxDBClient(url=cloud_url, token=cloud_token, org=cloud_org)
    gWriteApiCloud = gClientCloud.write_api(write_options=SYNCHRONOUS)

    if gPrint:
        print("done with setup - tracking local and cloud")
    return

def sendDataPoint(measurements):
    '''send datapoint to both databases'''
    global gWriteApiLocal, gWriteApiCloud, gPrint
    
    # Wysyłka lokalna
    try:
        gWriteApiLocal.write(bucket=local_bucket, org=local_org, record=measurements)
    except Exception as e:
        if gPrint:
            print(f"Error writing to Local InfluxDB: {e}")

    # Wysyłka do chmury
    try:
        gWriteApiCloud.write(bucket=cloud_bucket, org=cloud_org, record=measurements)
    except Exception as e:
        if gPrint:
            print(f"Error writing to Cloud InfluxDB: {e}")

    return

def main():
    global gPrint
    setup()

    loopCount = 0
    while True:
        loopCount += 1
        try:
            # Usuwanie wpisów starszych niż 60 sekund dla obliczeń CPM
            while counts and counts[0] < datetime.datetime.now() - datetime.timedelta(seconds=60):
                counts.popleft()
        except IndexError:
            pass

        if loopCount == 10:
            loopCount = 0
            cpm_value = int(len(counts))
            microsieverts = cpm_value * usvh_factor
            
            measurements = [
              {
                'measurement': 'radiation',
                'fields': {
                    'cpm': cpm_value,
                    'usvh': microsieverts
                    }
               }
            ]
            
            if gPrint:
                print(f"Current measurement: {cpm_value} CPM, {microsieverts:.4f} uSv/h")
            
            sendDataPoint(measurements)
            
            # Dodana obsługa alertu Telegram
            check_and_send_telegram(microsieverts)

        time.sleep(1)

if __name__ == "__main__":
    main()

