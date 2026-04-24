# buildozer.spec requirements:
#   flet, requests

import os
from pathlib import Path
from urllib.parse import quote

import flet as ft
import requests

SERVER_BASE_URL = os.getenv("GUITAR_SERVER_URL", "http://192.168.1.127:5000")
REQUEST_TIMEOUT_SECONDS = 3


def strip_extension(filename: str) -> str:
    return Path(filename).stem


def main(page: ft.Page):
    page.title = "Guitar Tone Remote"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0B0F14"
    page.padding = 0
    page.window_min_width = 360
    page.window_min_height = 640
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH

    current_filename = {"value": "No preset loaded"}
    all_presets: list[str] = []
    favorite_presets: set[str] = set()

    status_text = ft.Text(
        "Ready",
        color="#9AA5B1",
        size=12,
    )

    now_playing_title = ft.Text(
        "No preset loaded",
        color=ft.Colors.WHITE,
        size=14,
        weight=ft.FontWeight.W_600,
        overflow=ft.TextOverflow.ELLIPSIS,
    )

    list_view = ft.ListView(
        expand=True,
        spacing=8,
        padding=ft.padding.only(left=12, right=12, top=12, bottom=96),
        auto_scroll=False,
    )

    def show_error(message: str):
        page.snack_bar = ft.SnackBar(
            content=ft.Text(message),
            bgcolor="#B00020",
            behavior=ft.SnackBarBehavior.FLOATING,
        )
        page.snack_bar.open = True
        page.update()

    def set_status(message: str):
        status_text.value = message
        page.update()

    def api_get(path: str):
        url = f"{SERVER_BASE_URL}{path}"
        try:
            response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
            response.raise_for_status()
            return response
        except requests.RequestException:
            host = SERVER_BASE_URL.replace("http://", "").replace("https://", "").split(":")[0]
            show_error(f"Server at {host} not found!")
            return None

    def refresh_list(_=None):
        response = api_get("/list")
        if response is None:
            return

        try:
            presets = response.json()
            if not isinstance(presets, list):
                raise ValueError("Invalid response shape")
        except Exception:
            show_error("Invalid response from /list endpoint")
            return

        all_presets.clear()
        all_presets.extend([str(p) for p in presets])
        build_list()
        set_status(f"Loaded {len(all_presets)} presets")

    def play_preset(filename: str):
        response = api_get(f"/play/{quote(filename)}")
        if response is None:
            return

        current_filename["value"] = filename
        now_playing_title.value = strip_extension(filename)
        set_status(f"Loaded preset: {strip_extension(filename)}")

    def send_transport_command(action: str):
        # Generic transport calls for UI controls. Backend can implement these as needed.
        response = api_get(f"/control/{quote(action)}")
        if response is not None:
            set_status(f"Transport: {action}")
        else:
            set_status(f"Transport failed: {action}")

    def toggle_favorite(filename: str):
        if filename in favorite_presets:
            favorite_presets.remove(filename)
        else:
            favorite_presets.add(filename)
        build_list()

    def create_tile(filename: str) -> ft.Control:
        title = strip_extension(filename)
        favorite_icon = (
            ft.Icons.STAR if filename in favorite_presets else ft.Icons.STAR_BORDER
        )

        return ft.Container(
            border_radius=14,
            bgcolor="#111821",
            ink=True,
            on_click=lambda e, f=filename: play_preset(f),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=12,
                        controls=[
                            ft.Container(
                                width=52,
                                height=52,
                                border_radius=10,
                                bgcolor="#1D2A35",
                                alignment=ft.alignment.center,
                                content=ft.Icon(
                                    ft.Icons.MUSIC_NOTE,
                                    color="#14B8A6",
                                    size=28,
                                ),
                            ),
                            ft.Column(
                                spacing=2,
                                tight=True,
                                controls=[
                                    ft.Text(
                                        title,
                                        color=ft.Colors.WHITE,
                                        size=16,
                                        weight=ft.FontWeight.W_600,
                                    ),
                                    ft.Text(
                                        "Preset",
                                        color="#8FA2B8",
                                        size=12,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.IconButton(
                        icon=favorite_icon,
                        icon_color="#FF8A3D",
                        tooltip="Favorite",
                        on_click=lambda e, f=filename: toggle_favorite(f),
                    ),
                ],
            ),
            padding=12,
        )

    def build_list():
        selected_tab = tabs.selected_index if tabs.selected_index is not None else 0
        source = all_presets if selected_tab == 0 else [
            p for p in all_presets if p in favorite_presets
        ]

        list_view.controls = [create_tile(filename) for filename in source]
        if not source:
            list_view.controls = [
                ft.Container(
                    alignment=ft.alignment.center,
                    padding=24,
                    content=ft.Text(
                        "No presets found" if selected_tab == 0 else "No favorites yet",
                        color="#7A8796",
                    ),
                )
            ]
        page.update()

    tabs = ft.Tabs(
        selected_index=0,
        animation_duration=150,
        indicator_color="#14B8A6",
        label_color=ft.Colors.WHITE,
        unselected_label_color="#8FA2B8",
        tabs=[
            ft.Tab(text="ALL PRESETS"),
            ft.Tab(text="FAVORITES"),
        ],
        on_change=lambda e: build_list(),
    )

    top_bar = ft.Container(
        bgcolor="#0E141B",
        padding=ft.padding.fromLTRB(12, 12, 12, 8),
        content=ft.Column(
            spacing=8,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(
                            "Guitar Tone Remote",
                            size=20,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.REFRESH,
                            icon_color="#14B8A6",
                            tooltip="Refresh presets",
                            on_click=refresh_list,
                        ),
                    ],
                ),
                tabs,
            ],
        ),
    )

    playback_bar = ft.Container(
        bgcolor="#121A23",
        border=ft.border.only(top=ft.border.BorderSide(1, "#223040")),
        padding=ft.padding.symmetric(horizontal=10, vertical=8),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(
                    expand=True,
                    content=ft.Column(
                        spacing=2,
                        tight=True,
                        controls=[
                            ft.Text("Currently Playing", size=11, color="#8FA2B8"),
                            now_playing_title,
                        ],
                    ),
                ),
                ft.Row(
                    spacing=2,
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.SKIP_PREVIOUS,
                            icon_color="#FF8A3D",
                            on_click=lambda e: send_transport_command("previous"),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.PLAY_ARROW,
                            icon_color="#14B8A6",
                            on_click=lambda e: send_transport_command("play_pause"),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.SKIP_NEXT,
                            icon_color="#FF8A3D",
                            on_click=lambda e: send_transport_command("next"),
                        ),
                    ],
                ),
            ],
        ),
    )

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                expand=True,
                spacing=0,
                controls=[
                    top_bar,
                    status_text,
                    ft.Container(content=list_view, expand=True),
                    playback_bar,
                ],
            ),
        )
    )

    refresh_list()


if __name__ == "__main__":
    ft.app(target=main)
