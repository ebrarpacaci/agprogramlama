from __future__ import annotations

import datetime
import random
import socket
import time
from typing import Dict

from config import (
    CROWD_DETECTOR_HOST,
    CROWD_DETECTOR_PORT,
    NVR_SEND_INTERVAL,
    STATIONS,
)
from socket_utils import recv_json, send_json


class NvrCamera:
    def __init__(self) -> None:
        self.target_host = CROWD_DETECTOR_HOST
        self.target_port = CROWD_DETECTOR_PORT
        self.interval = NVR_SEND_INTERVAL
        self.stations = STATIONS

    @staticmethod
    def get_timestamp() -> str:
        return datetime.datetime.now().strftime("%H:%M:%S")

    def generate_crowd_data(self) -> Dict[str, int]:
        data: Dict[str, int] = {}
        for station in self.stations:
            spike = random.random() < 0.20
            count = random.randint(80, 200) if spike else random.randint(0, 100)
            data[station] = count
        return data

    @staticmethod
    def classify_for_display(count: int) -> str:
        if count >= 101:
            return "🔴 KRİTİK"
        if count >= 71:
            return "🟠 YÜKSEK"
        if count >= 31:
            return "🟡 ORTA"
        return "🟢 DÜŞÜK"

    def print_table(self, crowd_data: Dict[str, int]) -> None:
        print(f"  {'Durak':<20} {'Kişi Sayısı':>12}  {'Durum':>10}")
        print(f"  {'─'*20}  {'─'*12}  {'─'*10}")
        for station, count in crowd_data.items():
            print(f"  {station:<20} {count:>12}  {self.classify_for_display(count):>10}")

    def send_to_detector(self, crowd_data: Dict[str, int]) -> None:
        payload = {
            "source": "NVR_CAMERA",
            "timestamp": self.get_timestamp(),
            "data": crowd_data,
        }

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.connect((self.target_host, self.target_port))
                send_json(sock, payload)
                ack = recv_json(sock)
                print(f"  [ACK] CrowdDetector → {ack.get('message', 'Yanıt yok')}")
        except ConnectionRefusedError:
            print(
                f"  [HATA] CrowdDetector'a bağlanılamadı "
                f"({self.target_host}:{self.target_port})."
            )

    def run(self) -> None:
        print("=" * 60)
        print("  📷 NVR KAMERA SİSTEMİ BAŞLADI")
        print(f"  Hedef : {self.target_host}:{self.target_port}")
        print(f"  Gönderim aralığı : {self.interval} sn")
        print(f"  İzlenen durak sayısı : {len(self.stations)}")
        print("=" * 60)

        cycle = 1
        while True:
            print(f"\n{'─'*60}")
            print(f"  [{self.get_timestamp()}] 📡 Döngü #{cycle} – Kamera taraması")
            crowd_data = self.generate_crowd_data()
            self.print_table(crowd_data)
            print("\n  ➤ CrowdDetector'a gönderiliyor...")
            self.send_to_detector(crowd_data)
            cycle += 1
            time.sleep(self.interval)


if __name__ == "__main__":
    NvrCamera().run()
