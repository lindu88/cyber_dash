from kismet_rest import Devices
import random as rd


class KismetWiFiTracker:
    def __init__(self, host="http://127.0.0.1:2501", username=None, password=None):
        self.device_client = Devices(
            host_uri=host,
            username=username,
            password=password
        )
        self.fields = [
            "kismet.device.base.macaddr",
            "kismet.device.base.type",
            "kismet.common.signal.last_signal_dbm",
            "dot11.device"
        ]

    def update_top_ssids(self):
        try:
            devices = self.device_client.all(fields=self.fields)
            wifi_networks = {}

            for device in devices:
                if "dot11" not in device.get("kismet.device.base.type", "").lower():
                    continue

                mac = device.get("kismet.device.base.macaddr", "")
                signal = device.get("kismet.common.signal.last_signal_dbm", -100)

                if signal == 0:
                    signal = -100

                dot11_data = device.get("dot11.device", {})
                ssid_map = dot11_data.get("dot11.device.advertised_ssid_map", [])

                for ssid_entry in ssid_map:
                    ssid = ssid_entry.get("dot11.advertisedssid.ssid", "").strip()
                    if not ssid:
                        ssid = "<Hidden SSID>"

                    if mac not in wifi_networks or signal > wifi_networks[mac]["signal"]:
                        wifi_networks[mac] = {"ssid": ssid, "signal": signal}

            sorted_nets = sorted(wifi_networks.values(), key=lambda x: x["signal"], reverse=True)

            output_strings = []
            for net in sorted_nets[:5]:
                output_strings.append(f"SSID: {net['ssid']} | Strength: {net['signal']} dBm")

            while len(output_strings) < 5:
                output_strings.append("SSID: <No Device> | Strength: -100 dBm")

            return output_strings

        except Exception:
            return ["Error connecting to Kismet API"] * 5

    def mock_update_ssids(self):
        l = []
        for i in range(0,5):
            l.append(str(rd.randint(-0, 5)))
        return l
    def mock_adsb(self):
        plane_cords = [(698,132),(678,23),(150,150)]
        dir_vec = [0.1,-1]
        user_loc = (0,0)

        return user_loc, dir_vec, plane_cords
