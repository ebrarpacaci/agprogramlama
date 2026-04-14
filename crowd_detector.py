from __future__ import annotations

import datetime
import socket
import threading
from typing import Dict

from config import (
    CONTROL_CENTER_HOST,
    CONTROL_CENTER_PORT,
    CROWD_DETECTOR_HOST,
    CROWD_DETECTOR_PORT,
    CROWD_LEVELS,
    DISPATCH_THRESHOLD,
)
from socket_utils import recv_json, send_json


class CrowdDetector:
    def __init__(self) -> None:
        self.host = CROWD_DETECTOR_HOST
        self.port = CROWD_DETECTOR_PORT
        self.center_host = CONTROL_CENTER_HOST
        self.center_port = CONTROL_CENTER_PORT

    @staticmethod
    def get_timestamp() -> str:
        return datetime.datetime.now().strftime("%H:%M:%S")

    @staticmethod
    def classify_crowd(count: int) -> str:
        for level, (low, high) in CROWD_LEVELS.items():
            if low <= count <= high:
                return level
        return "KRİTİK"

    def analyze(self, raw_data: Dict[str, int]) -> Dict[str, Dict[str, int | str]]:
        alerts: Dict[str, Dict[str, int | str]] = {}
        for station, count in raw_data.items():
            level = self.classify_crowd(count)
            if count >= DISPATCH_THRESHOLD:
                alerts[station] = {"count": count, "level": level}
        return alerts

    def forward_to_center(self, alerts: Dict[str, Dict[str, int | str]], original_timestamp: str) -> None:
        if not alerts:
            return

        payload = {
            "source": "CROWD_DETECTOR",
            "timestamp": original_timestamp,
            "alerts": alerts,
        }

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.connect((self.center_host, self.center_port))
                send_json(sock, payload)
                ack = recv_json(sock)
                print(f"  [ACK] ControlCenter → {ack.get('message', 'Yanıt yok')}")
        except ConnectionRefusedError:
            print(
                f"  [HATA] ControlCenter'a bağlanılamadı "
                f"({self.center_host}:{self.center_port})."
            )

    def handle_client(self, conn: socket.socket, addr) -> None:
        with conn:
            try:
                message = recv_json(conn)
                timestamp = str(message.get("timestamp", "?"))
                crowd_raw = message.get("data", {})
                if not isinstance(crowd_raw, dict):
                    raise ValueError("Geçersiz veri formatı")

                print(f"\n{'─'*60}")
                print(f"  [{self.get_timestamp()}] 🔍 NVR verisi alındı (kamera: {timestamp})")

                alerts = self.analyze(crowd_raw)

                if alerts:
                    print(f"  ⚠️ {len(alerts)} kritik durak tespit edildi:")
                    for station, info in alerts.items():
                        print(f"       → {station:<20} {info['count']} kişi [{info['level']}]")
                    print("  ➤ ControlCenter'a iletiliyor...")
                    self.forward_to_center(alerts, timestamp)
                else:
                    print("  ✅ Tüm duraklar normal seviyede. Uyarı gönderilmedi.")

                send_json(conn, {"status": "OK", "message": "Analiz tamamlandı"})
            except Exception as exc:
                send_json(conn, {"status": "ERROR", "message": str(exc)})

    def run(self) -> None:
        print("=" * 60)
        print("  🔍 KALABALIK TESPİT SİSTEMİ BAŞLADI")
        print(f"  Dinleniyor : {self.host}:{self.port}")
        print(f"  Araç gönderme eşiği : {DISPATCH_THRESHOLD} kişi")
        print("=" * 60)

        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen(10)
        print("\n  Bağlantı bekleniyor...\n")

        while True:
            conn, addr = server.accept()
            threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    CrowdDetector().run()
