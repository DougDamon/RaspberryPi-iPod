import json
from pathlib import Path

import pygame


class ThemeService:
    def __init__(self, configuration):
        root = Path(configuration.ThemeDirectory)
        self.default_directory = root / 'default'
        self.active_directory = root / configuration.ThemeName
        self.default = self._load(self.default_directory)
        if self.active_directory == self.default_directory:
            self.active = self.default
        elif (self.active_directory / 'theme.json').is_file():
            self.active = self._load(self.active_directory)
        else:
            print(f'Theme {configuration.ThemeName!r} not found; using default.')
            self.active = {}

    @staticmethod
    def _load(directory):
        with (directory / 'theme.json').open(encoding='utf-8') as file:
            return json.load(file)

    def get_color(self, name):
        colors = self.active.get('colors', {})
        return pygame.Color(colors.get(name, self.default['colors'][name]))

    def get_font(self, name):
        defaults = self.default['fonts'][name]
        overrides = self.active.get('fonts', {}).get(name, {})
        settings = {**defaults, **overrides}
        path = settings.get('path')
        if path:
            directory = self.active_directory if 'path' in overrides else self.default_directory
            font = pygame.font.Font(str(directory / path), settings['size'])
        else:
            font = pygame.font.SysFont(settings.get('name'), settings['size'])
        font.set_bold(settings.get('bold', False))
        font.set_italic(settings.get('italic', False))
        return font

    def get_icon_path(self, name):
        path = self.active.get('icons', {}).get(name)
        if path:
            candidate = self.active_directory / path
            if candidate.is_file():
                return candidate
        return self.default_directory / self.default['icons'][name]

    def get_icon(self, name):
        return pygame.image.load(str(self.get_icon_path(name)))
