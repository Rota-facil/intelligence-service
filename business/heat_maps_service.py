import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
import requests

from http_routes.dto.create_route_heat_map_request_dto import RouteHeatMapRequestDTO
from http_routes.dto.point_request_dto import PointRequestDto


BASE_ROTA_FACIL_URL = os.environ.get("BASE_ROTA_FACIL_URL", "http://localhost:8080")
ROTA_FACIL_API_KEY = os.environ.get("ROTA_FACIL_API_KEY", "050ec8ba-3db7-42ac-a235-1ca9f5bb3dfd"),

MAPBOX_ACCESS_TOKEN = os.environ.get("MAPBOX_ACCESS_TOKEN", "mapbox_token")
CHROMIUM_PATH = os.environ.get("CHROMIUM_PATH", "chromium_path")


class HeatMapService:
    def make_heat_map(self, route_heat_map: RouteHeatMapRequestDTO):
        data_frame = self.__build_data_frame(route_heat_map.points)
        img_bytes = self.__render_mapbox_heat_map(data_frame)

        files = {
            "file": (
                "heatmap.png",
                img_bytes,
                "image/png"
            )
        }

        current_user = route_heat_map.currentUser

        url = f"{BASE_ROTA_FACIL_URL}/files/heat-map/{route_heat_map.routeId}"

        response = requests.post(
            url,
            files=files,
            headers= {
                'x-api-key': str(ROTA_FACIL_API_KEY),
                'x-user-id': str(current_user.userId),
                'x-user-email': current_user.email,
                'x-user-role': current_user.role,
                'x-prefecture-id': str(current_user.prefectureId),
            }
        )

        response.raise_for_status()

        file_response = response.json()

        return file_response["url"]

    def __build_data_frame(self, locations: list[PointRequestDto]):
        latitude = []
        longitude = []

        for location in locations:
            latitude.append(location.latitude)
            longitude.append(location.longitude)

        df = pd.DataFrame({
            "lat": latitude,
            "lon": longitude
        })

        return df

    def __render_mapbox_heat_map(self, df: pd.DataFrame) -> bytes:
        if df.empty:
            raise ValueError("Não há pontos suficientes para gerar o mapa de calor")
        if not MAPBOX_ACCESS_TOKEN:
            raise RuntimeError(
                "MAPBOX_ACCESS_TOKEN não configurado para gerar o mapa de calor"
            )

        grouped_points = (
            df.assign(lat_key=df["lat"].round(5), lon_key=df["lon"].round(5))
            .groupby(["lat_key", "lon_key"], as_index=False)
            .agg(
                lat=("lat", "mean"),
                lon=("lon", "mean"),
                occurrences=("lat", "size"),
            )
        )
        max_occurrences = max(int(grouped_points["occurrences"].max()), 1)
        features = [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(row.lon), float(row.lat)],
                },
                "properties": {
                    "weight": float(row.occurrences / max_occurrences),
                    "occurrences": int(row.occurrences),
                },
            }
            for row in grouped_points.itertuples()
        ]

        bounds = [
            [float(grouped_points["lon"].min()), float(grouped_points["lat"].min())],
            [float(grouped_points["lon"].max()), float(grouped_points["lat"].max())],
        ]
        html = f"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <link href="https://api.mapbox.com/mapbox-gl-js/v3.15.0/mapbox-gl.css" rel="stylesheet">
  <style>
    html, body, #map {{ width: 960px; height: 540px; margin: 0; padding: 0; }}
    body {{ overflow: hidden; background: #e8e4de; }}
    .mapboxgl-ctrl-attrib {{ font-size: 10px; }}
  </style>
</head>
<body>
  <div id="map"></div>
  <script src="https://api.mapbox.com/mapbox-gl-js/v3.15.0/mapbox-gl.js"></script>
  <script>
    mapboxgl.accessToken = {json.dumps(MAPBOX_ACCESS_TOKEN)};
    const points = {json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":"))};
    const map = new mapboxgl.Map({{
      container: "map",
      style: "mapbox://styles/mapbox/streets-v12",
      bounds: {json.dumps(bounds)},
      fitBoundsOptions: {{ padding: 70, maxZoom: 15 }},
      interactive: false,
      attributionControl: true
    }});

    map.on("load", () => {{
      map.addSource("boarding-points", {{ type: "geojson", data: points }});
      map.addLayer({{
        id: "boarding-heatmap",
        type: "heatmap",
        source: "boarding-points",
        maxzoom: 18,
        paint: {{
          "heatmap-weight": ["interpolate", ["linear"], ["get", "weight"], 0, 0, 1, 1],
          "heatmap-intensity": ["interpolate", ["linear"], ["zoom"], 10, 1, 15, 2],
          "heatmap-radius": ["interpolate", ["linear"], ["zoom"], 10, 18, 15, 32, 18, 42],
          "heatmap-opacity": 0.88,
          "heatmap-color": [
            "interpolate", ["linear"], ["heatmap-density"],
            0, "rgba(37, 99, 235, 0)",
            0.15, "rgb(37, 99, 235)",
            0.35, "rgb(6, 182, 212)",
            0.55, "rgb(34, 197, 94)",
            0.75, "rgb(250, 204, 21)",
            0.9, "rgb(249, 115, 22)",
            1, "rgb(239, 29, 15)"
          ]
        }}
      }});
      map.addLayer({{
        id: "boarding-points-center",
        type: "circle",
        source: "boarding-points",
        paint: {{
          "circle-radius": ["interpolate", ["linear"], ["get", "weight"], 0, 2, 1, 5],
          "circle-color": "#fff200",
          "circle-opacity": 0.75,
          "circle-stroke-color": "#6b21a8",
          "circle-stroke-width": 1.5
        }}
      }});
    }});
  </script>
</body>
</html>
"""

        chromium = CHROMIUM_PATH or shutil.which("chromium") or shutil.which("google-chrome")
        if not chromium:
            raise RuntimeError("Chromium não encontrado para renderizar o mapa")

        with tempfile.TemporaryDirectory(prefix="rota-facil-heatmap-") as temp_dir:
            html_path = Path(temp_dir) / "map.html"
            image_path = Path(temp_dir) / "heatmap.png"
            html_path.write_text(html, encoding="utf-8")
            command = [
                chromium,
                "--headless=new",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--hide-scrollbars",
                "--no-first-run",
                "--disable-extensions",
                "--disable-background-networking",
                f"--user-data-dir={Path(temp_dir) / 'chrome-profile'}",
                "--window-size=960,540",
                "--virtual-time-budget=10000",
                "--run-all-compositor-stages-before-draw",
                f"--screenshot={image_path}",
                str(html_path),
            ]
            try:
                subprocess.run(
                    command,
                    check=True,
                    capture_output=True,
                    timeout=60,
                )
            except subprocess.TimeoutExpired as error:
                if image_path.exists() and image_path.stat().st_size > 0:
                    return image_path.read_bytes()
                raise RuntimeError(
                    "Chromium não terminou a renderização do mapa em 60 segundos"
                ) from error

            return image_path.read_bytes()
