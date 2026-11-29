import os
from pathlib import Path
#import time
import datetime
import random

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame

#from pygame.font import Font

from io import BytesIO

from PIL import  Image
from common.ui.framebuffer_display import FramebufferDisplay
from common.config.settings import ConfigService
from common.config.theme import ThemeService
from common.audio.player import AudioPlayback
from common.library.music_database import MusicDB
#from common.input.rotary import RotaryEncoder
   
class piPodGUI(AudioPlayback, MusicDB):
    def __init__(self):
#        super().__init__
        AudioPlayback.__init__(self)
        MusicDB.__init__(self)
        # Use one database instance for playback and UI state.
        self.musicDB = self
        self.playback_queue_loaded = False
        self.restorePlaybackSettings()
        pygame.display.set_caption('piPod')
        
        # piPod config file
        self.configuration = ConfigService()
        self.Screens = self.configuration.Screens
        self.ScreenNavigation = self.configuration.ScreenNavigation
        
        self.theme = ThemeService(self.configuration)
        
        # Pygame display setup
        self.window_surface = pygame.display.set_mode((320, 240))
        self.background = pygame.Surface((320, 240))
        self.background.fill(self.theme.get_color('background'))

        
        
        self.needs_redraw = True
        self.needs_position_redraw = False
        
                                                                
        
        self.CurrentPlaylistId = self.getCurrentPlaylistId()
        self.CurrentPlaylistInfo = self.getCurrentPlaylistInfo()
            
        self.CurrentTrackId = self.getCurrentTrackId()
        self.NextPlaylistId = None
        self.NextTrackId = None
        self.AutoPlayOnStart = False
        

        self.NoAblumArtFile = os.path.join(self.configuration.ImageDirectory,  self.configuration.NoAlbumArt)

        self.ImageNoAblumArt = pygame.image.load(self.NoAblumArtFile)
        self.CurrentAlbumArt = self.ImageNoAblumArt
        self.CurrentTitle = ''
        self.CurrentArtist = ''
        self.CurrentAlbum = ''
        self.CurrentGenre = ''
        self.CurrentPlaylist = ''
        self.CurrentPosition = 0
        self.CurrentPositionPercent = 0
        self.StartPlaybackPosition = 0
        self.CurrentPositionFormat = '00:00'
        self.CurrentDurationSeconds = 0
        self.CurrentDurationFormat = '00:00'
        self.LastMPDFile = None
        
        
        self.framebuffer_display = FramebufferDisplay()
         
        
        
        
        self.navigationPath = []
        self.QUIT = pygame.QUIT
        
        self.now_playing_surface = pygame.Surface(
            (320, 240),
            depth=32
        )
        
        # Shared direct-framebuffer UI appearance
        self.ui_background = self.theme.get_color('background')
        self.ui_text = self.theme.get_color('text')
        self.ui_selected = self.theme.get_color('selected_fill')
        self.ui_selected_text = self.theme.get_color('selected_text')
        self.ui_selection_border = self.theme.get_color('selection_border')

        self.ui_font = self.theme.get_font('navigation')
        self.ui_small_font = self.theme.get_font('small')
        self.ui_title_font = self.theme.get_font('title')
        self.ui_info_font = self.theme.get_font('info')
        self.ui_control_font = self.theme.get_font('control')

        # Load theme icons once, rather than on every redraw.
        self.now_playing_icons = {}
        for name in ('play', 'pause', 'forward', 'rewind',
                     'repeat_off', 'repeat_on', 'repeat_one',
                     'shuffle_off', 'shuffle_on'):
            try:
                self.now_playing_icons[name] = self.theme.get_icon(name).convert_alpha()
            except (OSError, pygame.error) as error:
                print(f"Unable to load icon {name}: {error}")

        # Direct list appearance
        self.list_background = self.ui_background
        self.list_text = self.ui_text
        self.list_selected = self.ui_selected
        
        self.list_font = self.ui_font
        self.list_position_font = self.ui_small_font
        
        # Now Playing appearance
        self.now_playing_background = self.ui_background
        self.now_playing_text = self.ui_text
        self.now_playing_selected = self.ui_selected
        
        self.now_playing_title_font = self.ui_title_font
        self.now_playing_info_font = self.ui_info_font
        self.now_playing_control_font = self.ui_control_font
        self.now_playing_position_font = self.ui_title_font
        
        self.now_playing_position_area = pygame.Rect(0, 185, 320, 23)
        self.volume_file = Path(self.configuration.HomeDirectory) / ".piPod" / "volume.txt"
        self.saved_volume = None
        self.volume_level = self.mpd.get_volume()
        self.restoreVolume()
        self.battery_level = None
        self.power_status = 'unknown'
        
        self.list_row_height = 30
        self.list_top = 29
        self.list_left = 12
        self.list_width = 296
        self.list_visible_rows = 6
        
        self.list_first_visible = {
            "Main": 0,
            "Music": 0,
            "AvailablePlaylists": 0,
            "PlaylistTracks": 0,
            "Artists": 0,
            "Albums": 0,
            "Genres": 0,
            "ArtistAlbums": 0,
            "Tools": 0,
            "Import": 0,
            "Download": 0,
            "YouTubePlaylists": 0,
        }
        
        #Audio Import Results
        self.ImportResult = {
            "imported": 0,
            "skipped": 0,
            "errors": 0,
        }
        
    def getClock(self):
        return pygame.time.Clock()
      
    def getEvent(self):
        events = pygame.event.get()
        return events
    def markDirty(self):
        self.needs_redraw = True

    def clearDirty(self):
        self.needs_redraw = False

    def isDirty(self):
        return self.needs_redraw
    
    def markPositionDirty(self):
        self.needs_position_redraw = True

    def clearPositionDirty(self):
        self.needs_position_redraw = False

    def isPositionDirty(self):
        return self.needs_position_redraw
    
    def drawStatusBar(self, surface):
        color = self.ui_text
        surface.fill(self.ui_background, pygame.Rect(0, 0, 320, 24))
        pygame.draw.line(surface, color, (8, 23), (312, 23))

        # Speaker and eight volume segments.
        pygame.draw.polygon(surface, color,
                            [(12, 8), (17, 8), (24, 3),
                             (24, 17), (17, 12), (12, 12)])
        level = self.volume_level
        for index in range(8):
            rect = pygame.Rect(31 + index * 7, 5, 5, 12)
            pygame.draw.rect(surface, color, rect, 1)
            if level is not None and level >= 0:
                fraction = max(0, min(1, level * 8 / 100 - index))
                height = round(10 * fraction)
                if height:
                    pygame.draw.rect(surface, color,
                                     (rect.x + 1, rect.bottom - 1 - height, 3, height))
        volume_text = '?' if level is None or level < 0 else f'{level}%'
        surface.blit(self.ui_small_font.render(volume_text, True, color), (92, 4))

        # Battery area stays clear of the menu-position counter.
        status = self.power_status
        pygame.draw.rect(surface, color, (266, 4, 38, 14), 1, border_radius=2)
        pygame.draw.rect(surface, color, (305, 8, 3, 6))
        if status == 'charging':
            pygame.draw.polygon(surface, color,
                                [(285, 5), (278, 12), (284, 12),
                                 (282, 18), (292, 9), (286, 9)])
            label = self.ui_small_font.render('Chg', True, color)
            surface.blit(label, label.get_rect(midright=(261, 11)))
        elif status == 'full':
            pygame.draw.rect(surface, color, (269, 7, 32, 8))
            label = self.ui_small_font.render('Full', True, color)
            surface.blit(label, label.get_rect(midright=(261, 11)))
        elif status == 'battery' and self.battery_level is not None:
            width = round(32 * self.battery_level / 100)
            if width:
                pygame.draw.rect(surface, color, (269, 7, width, 8))
            label = self.ui_small_font.render(f'{self.battery_level}%', True, color)
            surface.blit(label, label.get_rect(midright=(261, 11)))
        else:
            label = self.ui_small_font.render('?', True, color)
            surface.blit(label, label.get_rect(center=(285, 11)))
            if status == 'external_unknown':
                label = self.ui_small_font.render('USB', True, color)
                surface.blit(label, label.get_rect(midright=(261, 11)))

    def setBatteryStatus(self, level, power_status):
        if (level, power_status) != (self.battery_level, self.power_status):
            self.battery_level = level
            self.power_status = power_status
            self.markDirty()

    def drawPiTFTButtons(self, surface, screen_name=None):
        if screen_name is None:
            screen_name = self.CurrentScreen
        now_playing = screen_name == 'NowPlaying'
        labels = ('Home', 'Back', 'Info' if now_playing else 'Now Playing', 'Lock')
        surface.fill(self.ui_background, pygame.Rect(0, 212, 320, 28))
        for index, label in enumerate(labels):
            rect = pygame.Rect(2 + index * 80, 214, 76, 25)
            enabled = (index < 2 or (index == 2 and not now_playing))
            selected = now_playing and label in ('Home', 'Back') and self.CurrentScreenElement == label
            color = self.ui_text if enabled else self.ui_text.lerp(self.ui_background, 0.55)
            if selected:
                pygame.draw.rect(surface, self.ui_selected, rect)
            pygame.draw.rect(surface, self.ui_selection_border if selected else color, rect, 1)
            text = self.ui_small_font.render(label, True, self.ui_selected_text if selected else color)
            if text.get_width() > rect.width - 4:
                width = rect.width - 4
                height = max(1, round(text.get_height() * width / text.get_width()))
                text = pygame.transform.smoothscale(text, (width, height))
            surface.blit(text, text.get_rect(center=rect.center))

    def updateDisplay(self):
        self.drawStatusBar(self.window_surface)
        self.drawPiTFTButtons(self.window_surface)
        self.framebuffer_display.update_full(
            self.window_surface
    )
        
    def quit(self):
        self.framebuffer_display.close()
        pygame.quit()
    
    
    def drawCurrentPosition(self):
        self.drawNowPlayingPositionDirect()
    
        self.framebuffer_display.update(
            self.now_playing_surface,
            self.now_playing_position_area
        )
    
        self.clearPositionDirty()
    
    def formatTrackTime(self,  Seconds):
        if Seconds < 3600:
            return str(datetime.timedelta(seconds=Seconds))[-5:]
        else:
            return str(datetime.timedelta(seconds=Seconds))
    def getNavigationPath(self):  
        return self.navigationPath
    
    def  popNavigationPath(self):
        return self.navigationPath.pop()
    
    def pushNavigationPath(self,  ScreenName):
        self.navigationPath.append(ScreenName)
    
    
    def MusicScreenHide(self):
        self.markDirty()
    
    def MusicScreenShow(self):
        self.drawMusicDirect()
        self.markDirty()
        
#    def NavigateMainScreen(self):
    def drawNowPlayingText(self, text, font, position):
        text_surface = font.render(
            str(text),
            True,
            self.now_playing_text
        )
    
        self.now_playing_surface.blit(
            text_surface,
            position
        )
        
        
    def drawNowPlayingControl(self, rect, text, element_name, icon_name=None):
        selected = (
            self.CurrentScreenElement == element_name
        )
    
        if selected:
            pygame.draw.rect(
                self.now_playing_surface,
                self.now_playing_selected,
                rect
            )
    
        pygame.draw.rect(
            self.now_playing_surface,
            self.ui_selection_border if selected else self.now_playing_text,
            rect,
            1
        )
    
        icon = self.now_playing_icons.get(icon_name)
        if icon is not None:
            # Fit inside the existing control without stretching the image.
            scale = min((rect.width - 4) / icon.get_width(),
                        (rect.height - 4) / icon.get_height())
            size = (max(1, round(icon.get_width() * scale)),
                    max(1, round(icon.get_height() * scale)))
            label = pygame.transform.smoothscale(icon, size)
        else:
            label = self.now_playing_control_font.render(
                text,
                True,
                self.ui_selected_text if selected else self.now_playing_text
            )

        label_x = (
            rect.x
            + (rect.width - label.get_width()) // 2
        )
    
        label_y = (
            rect.y
            + (rect.height - label.get_height()) // 2
        )
    
        self.now_playing_surface.blit(
            label,
            (label_x, label_y)
        )
        
    def drawNowPlayingControls(self):
        self.drawNowPlayingControl(
            pygame.Rect(10, 162, 55, 20),
            f"Shf {self.Shuffle}",
            "Shuffle",
            f"shuffle_{self.Shuffle.lower()}"
        )
    
        repeat_text = f"Rpt {self.Repeat}"
    
        self.drawNowPlayingControl(
            pygame.Rect(75, 162, 55, 20),
            repeat_text,
            "Repeat",
            f"repeat_{self.Repeat.lower()}"
        )
    
        self.drawNowPlayingControl(
            pygame.Rect(150, 130, 47, 40),
            "<<",
            "Rewind",
            "rewind"
        )
    
        play_text = (
            "Pause"
            if self.getAudioPlayingStatus()
            else "Play"
        )
    
        self.drawNowPlayingControl(
            pygame.Rect(204, 130, 47, 40),
            play_text,
            "Play/Pause",
            "pause" if self.getAudioPlayingStatus() else "play"
        )
    
        self.drawNowPlayingControl(
            pygame.Rect(258, 130, 47, 40),
            ">>",
            "Forward",
            "forward"
        )
    
    def drawNowPlayingPositionDirect(self):
        area = self.now_playing_position_area
        surface = self.now_playing_surface
        surface.fill(self.now_playing_background, area)

        progress_rect = pygame.Rect(60, 190, 200, 12)
        center_y = progress_rect.centery

        for text, center_x in ((self.CurrentPositionFormat, 29),
                               (self.CurrentDurationFormat, 291)):
            label = self.now_playing_position_font.render(
                str(text), True, self.now_playing_text
            )
            surface.blit(label, label.get_rect(center=(center_x, center_y)))

        pygame.draw.rect(surface, self.now_playing_text, progress_rect, 1)
        interior = progress_rect.inflate(-2, -2)
        percent = max(0, min(100, self.CurrentPositionPercent))
        fill_width = int(interior.width * percent / 100)
        if fill_width > 0:
            pygame.draw.rect(
                surface, self.now_playing_text,
                pygame.Rect(interior.x, interior.y, fill_width, interior.height)
            )


    def drawNowPlayingDirect(self):
#        print("ABOUT TO DRAW NOW PLAYING")
        self.now_playing_surface.fill(
            self.now_playing_background
        )
    
        album_art = pygame.transform.smoothscale(
            self.CurrentAlbumArt,
            (130, 130)
        )
    
        self.now_playing_surface.blit(
            album_art,
            (5, 28)
        )
    
        self.drawNowPlayingText(
            self.CurrentTitle,
            self.now_playing_title_font,
            (148, 29)
        )
    
        self.drawNowPlayingText(
            self.CurrentArtist,
            self.now_playing_info_font,
            (148, 49)
        )
    
        self.drawNowPlayingText(
            self.CurrentAlbum,
            self.now_playing_info_font,
            (148, 68)
        )
    
        self.drawNowPlayingText(
            self.CurrentGenre,
            self.now_playing_info_font,
            (148, 87)
        )
    
        self.drawNowPlayingText(
            self.CurrentPlaylist,
            self.now_playing_info_font,
            (148, 106)
        )
    
        self.drawStatusBar(self.now_playing_surface)
        self.drawNowPlayingControls()
        self.drawNowPlayingPositionDirect()
        self.drawPiTFTButtons(self.now_playing_surface, "NowPlaying")
    
#        print("UPDATING FULL FRAMEBUFFER")
        self.framebuffer_display.update_full(
            self.now_playing_surface
        )
#        print("FULL FRAMEBUFFER UPDATE COMPLETE")
        self.clearDirty()
        self.clearPositionDirty()
    
    def drawDirectList(self, screen_name, items):
        self.window_surface.fill(self.list_background)
        self.drawStatusBar(self.window_surface)
        self.drawPiTFTButtons(self.window_surface, screen_name)
    
        if len(items) == 0:
            message = self.list_font.render(
                "No items",
                True,
                self.list_text
            )
    
            self.window_surface.blit(
                message,
                (12, 30)
            )
    
            self.framebuffer_display.update_full(
                self.window_surface
            )
    
            self.clearDirty()
            return
    
        selected_index = (self.CurrentScreenElementIndex)
        
        if selected_index >= len(items):
            selected_index = 0
            self.CurrentScreenElementIndex = 0
    
        first_visible = self.list_first_visible[
            screen_name
        ]
    
        if selected_index >= first_visible + self.list_visible_rows:
            first_visible = (
                selected_index
                - self.list_visible_rows
                + 1
            )
    
        if selected_index < first_visible:
            first_visible = selected_index
    
        self.list_first_visible[
            screen_name
        ] = first_visible
    
        visible_items = items[
            first_visible:
            first_visible + self.list_visible_rows
        ]
    
        for row, item in enumerate(visible_items):
            item_index = first_visible + row
    
            y = (
                self.list_top
                + row * self.list_row_height
            )
    
            row_rect = pygame.Rect(
                self.list_left,
                y,
                self.list_width,
                self.list_row_height
            )
    
            if item_index == selected_index:
                pygame.draw.rect(
                    self.window_surface,
                    self.ui_selection_border,
                    row_rect,
                    2
                )
    
            label = self.list_font.render(
                str(item),
                True,
                self.ui_selected_text if item_index == selected_index else self.list_text
            )
    
            self.window_surface.blit(
                label,
                (
                    self.list_left + 6,
                    y + 5
                )
            )
    
        position_text = self.list_position_font.render(
            f"{selected_index + 1} / {len(items)}",
            True,
            self.list_text
        )
    
        self.window_surface.blit(
            position_text,
            position_text.get_rect(center=(185, 11))
        )
    
        self.framebuffer_display.update_full(
            self.window_surface
        )
    
        self.clearDirty()
    def drawMainDirect(self):
        main_items = self.ScreenNavigation.get(
            "Main",
            []
        )
    
        display_names = {
            "NowPlaying": "Now Playing",
            "Music": "Music",
            "OTR": "OTR",
            "Audiobooks": "Audiobooks",
            "Games": "Games",
            "Tools": "Tools",
        }
    
        items = [
            display_names.get(item, item)
            for item in main_items
        ]
    
        self.drawDirectList(
            "Main",
            items
        )
    
    def drawMusicDirect(self):
        music_items = self.ScreenNavigation.get(
            "Music",
            []
        )
    
        display_names = {
            "AvailablePlaylists": "Playlists",
            "Albums": "Albums",
            "Artists": "Artists",
            "Genres": "Genres",
        }
    
        items = [
            display_names.get(item, item)
            for item in music_items
        ]
    
        self.drawDirectList(
            "Music",
            items
        )
    
    def drawAvailablePlaylistsDirect(self):
        items = self.ScreenNavigation.get(
            "AvailablePlaylists",
            []
        )
    
        self.drawDirectList(
            "AvailablePlaylists",
            items
        )
    
    
    def drawPlaylistTracksDirect(self):
        items = self.ScreenNavigation.get(
            "PlaylistTracks",
            []
        )
    
        self.drawDirectList(
            "PlaylistTracks",
            items
        )
    
    def drawYouTubePlaylistsDirect(self):
        items = self.ScreenNavigation.get(
            "YouTubePlaylists",
            []
        )
    
        self.drawDirectList(
            "YouTubePlaylists",
            items
        )
    
    def YouTubePlaylistsScreenShow(self):
        self.drawYouTubePlaylistsDirect()
        self.markDirty()
        
    def drawArtistsDirect(self):
        items = self.ScreenNavigation.get(
            "Artists",
            []
        )
        self.drawDirectList(
            "Artists",
            items
        )
    
    def drawAlbumsDirect(self):
        items = self.ScreenNavigation.get(
            "Albums",
            []
        )
    
        self.drawDirectList(
            "Albums",
            items
        )
    
    def drawArtistAlbumsDirect(self):
        items = self.ScreenNavigation.get(
            "ArtistAlbums",
            []
        )
    
        self.drawDirectList(
            "ArtistAlbums",
            items
    )
    
    def drawGenresDirect(self):
        items = self.ScreenNavigation.get(
            "Genres",
            []
        )
    
        self.drawDirectList(
            "Genres",
            items
        )
        
    def drawToolsDirect(self):
        items = self.ScreenNavigation.get(
            "Tools",
            []
        )
    
        self.drawDirectList(
            "Tools",
            items
        )
    
    
    def drawImportDirect(self):
        items = self.ScreenNavigation.get(
            "Import",
            []
        )
    
        self.drawDirectList(
            "Import",
            items
        )    
    
    def drawImportResultDirect(self):
        self.window_surface.fill(
            self.list_background
        )
    
        title = self.list_font.render(
            "Import Music",
            True,
            self.list_text
        )
    
        imported = self.list_font.render(
            "Imported: " + str(
                self.ImportResult["imported"]
            ),
            True,
            self.list_text
        )
    
        skipped = self.list_font.render(
            "Skipped: " + str(
                self.ImportResult["skipped"]
            ),
            True,
            self.list_text
        )
    
        errors = self.list_font.render(
            "Errors: " + str(
                self.ImportResult["errors"]
            ),
            True,
            self.list_text
        )
    
        back = self.list_font.render(
            "Back",
            True,
            self.list_text
        )
    
        self.drawStatusBar(self.window_surface)
        self.window_surface.blit(title, (12, 30))
        self.window_surface.blit(imported, (12, 60))
        self.window_surface.blit(skipped, (12, 90))
        self.window_surface.blit(errors, (12, 120))
        self.window_surface.blit(back, (12, 190))
        self.drawPiTFTButtons(self.window_surface, "ImportResult")
    
        self.framebuffer_display.update_full(
            self.window_surface
        )
    
        self.clearDirty()
    
    def drawDownloadDirect(self):
        items = self.ScreenNavigation.get(
            "Download",
            []
        )
    
        self.drawDirectList(
            "Download",
            items
        )
    
    def DownloadScreenShow(self):
        self.drawDownloadDirect()
        self.markDirty()
        
       
    def NowPlayingScreenHide(self):
        self.markDirty()
        
        
        
    def Play(self):
        if self.CurrentTrackId is not None:
            self.playTrack()
            if self.CurrentScreen == 'NowPlaying':
                self.markDirty()

    def Pause(self):
        self.pauseTrack()
        self.markDirty()
    
    def restoreVolume(self):
        try:
            level = int(self.volume_file.read_text().strip())
            if not 0 <= level <= 100:
                raise ValueError('Saved volume is outside 0–100')
            self.mpd.set_volume(level)
            self.volume_level = self.mpd.get_volume()
            self.saved_volume = level
        except FileNotFoundError:
            pass  # Keep MPD's current level on the first run.
        except Exception as error:
            print('Could not restore volume:', error)

    def saveVolume(self):
        level = self.volume_level
        if level is None or not 0 <= level <= 100 or level == self.saved_volume:
            return
        try:
            self.volume_file.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.volume_file.with_suffix('.tmp')
            temporary.write_text(f'{level}\n')
            temporary.replace(self.volume_file)
            self.saved_volume = level
        except OSError as error:
            print('Could not save volume:', error)

    def adjustVolume(self, step):
        try:
            current = self.mpd.get_volume()
            if not 0 <= current <= 100:
                return
            target = max(0, min(100, current + step))
            if target != current:
                self.mpd.set_volume(target)
            level = self.mpd.get_volume()
            if level != self.volume_level:
                self.volume_level = level
                self.markDirty()
        except Exception as error:
            print('Could not adjust volume:', error)

    def VolumeUp(self):
        self.adjustVolume(5)

    def VolumeDown(self):
        self.adjustVolume(-5)

    def RepeatOff(self):
        self.setRepeatOff()
        self.savePlaybackSettings()
        self.markDirty()
    
    def RepeatOn(self):
        self.setRepeatPlaylist()
        self.savePlaybackSettings()
        self.markDirty()
        
    def RepeatOne(self):
        self.setRepeatOne()
        self.savePlaybackSettings()
        self.markDirty()
        
    def reorderPlaybackQueue(self, shuffle):
        # Keep MPD's queue and the database's playback order synchronized.
        # Move existing MPD song IDs; never clear, reload or seek the queue.
        tracks = self.getCurrentPlaylist()
        if tracks.empty:
            return False

        try:
            tracks = tracks.sort_values('TrackPlaybackOrder')
            original = []
            for _, row in tracks.iterrows():
                track_id = row['TrackId']
                track = self.getTrackFromDB(track_id).iloc[0]
                path = self.getMPDTrackPath(track['FileLocation'], track['FileName'])
                original.append((track_id, path))

            entries = self.mpd.get_playlist_entries()
            by_path = {entry['file']: entry['id'] for entry in entries}
            if (len(entries) != len(original) or
                    len(by_path) != len(entries) or
                    len({track_id for track_id, _ in original}) != len(original) or
                    set(by_path) != {path for _, path in original}):
                print('Cannot reorder playback: MPD queue does not uniquely match the active track list.')
                return False

            ordered = [(track_id, by_path[path]) for track_id, path in original]
            if shuffle:
                current_id = str(self.mpd.current_song().get('id', ''))
                current = [item for item in ordered if str(item[1]) == current_id]
                if not current:
                    print('Cannot shuffle playback: no current MPD track.')
                    return False
                remaining = [item for item in ordered if str(item[1]) != current_id]
                random.shuffle(remaining)
                ordered = current + remaining

            # Random mode must be off: the explicit queue defines the order.
            self.mpd.shuffle_off()
            self.mpd.reorder_playlist([song_id for _, song_id in ordered])
            for position, (track_id, _) in enumerate(ordered, start=1):
                self.setCurrentPlaybackOrder(track_id, position)
        except Exception as error:
            print('Could not reorder playback queue:', error)
            return False

        return True

    def ShuffleOff(self):
        if self.reorderPlaybackQueue(False):
            self.Shuffle = 'Off'
            self.savePlaybackSettings()
        self.markDirty()

    def ShuffleOn(self):
        if self.reorderPlaybackQueue(True):
            self.Shuffle = 'On'
            self.savePlaybackSettings()
        self.markDirty()
#    def setCurrentPlaylist(self, PlaylistId):
#        self.CurrentPlaylistId = PlaylistId
#        
#        CurrentTrackId = TrackId
#        self.setCurrentPlaylist(self.CurrentPlaylistId)
#        self.CurrentPlaylistInfo = self.getCurrentPlaylistInfo()
        
    def setSelectedTrack(self, TrackId):
        self.CurrentTrackId = TrackId
        dfTrack = self.getTrackFromDB(self.CurrentTrackId)
        CurrentDurationSeconds = dfTrack['DurationSeconds'][0].item()
        self.setCurrentTrack(self.CurrentTrackId, CurrentDurationSeconds, 0, 0)
        self.StartPlaybackPosition = 0
        self.CurrentPosition = 0
        self.CurrentPositionPercent = 0
        self.CurrentPositionFormat = '00:00'

    def refreshNowPlayingDisplay(self):
        currentTrackID3 = self.getTrackID3Tags(self.CurrentTrackId)
        currentPlaylist = self.getCurrentPlaylistInfo()
    
        currentArtwork = currentTrackID3['artwork']
        bytesCurrentImage = currentArtwork.first.data
        pilCurrentImage = Image.open(BytesIO(bytesCurrentImage))
        pilCurrentImage = pilCurrentImage.resize((150, 150), 0)
    
        self.CurrentAlbumArt = pygame.image.frombytes(
            pilCurrentImage.tobytes('raw'),
            (150, 150),
            'RGB'
        )
    
        self.CurrentTitle = str(currentTrackID3['title'])
        self.CurrentArtist = str(currentTrackID3['artist'])
        self.CurrentAlbum = str(currentTrackID3['album'])
        self.CurrentGenre = str(currentTrackID3['genre'])
        self.CurrentPlaylist = currentPlaylist.loc[0]['Playlist']
    
        self.CurrentDurationSeconds = int(round(float(str(currentTrackID3['#length']))))
        self.CurrentDurationFormat = self.formatTrackTime(self.CurrentDurationSeconds)
    
        self.CurrentPosition = int(round(self.getCurrentPosition()))
        self.CurrentPositionFormat = self.formatTrackTime(self.CurrentPosition)
    
        if self.CurrentDurationSeconds > 0:
            self.CurrentPositionPercent = (
                self.CurrentPosition / self.CurrentDurationSeconds
            ) * 100
        else:
            self.CurrentPositionPercent = 0
    
        if self.CurrentScreen == 'NowPlaying':
            self.drawNowPlayingDirect()
 
    def restorePlaybackSettings(self):
        settings = self.getTable('PlaybackSettings').all()
        if settings:
            saved = settings[0]
            if saved.get('Shuffle') in ('On', 'Off'):
                self.Shuffle = saved['Shuffle']
            if saved.get('Repeat') in ('On', 'Off', 'One'):
                self.Repeat = saved['Repeat']
        else:
            # Older versions saved queue order but not the shuffle flag.
            queue = self.getCurrentPlaylist()
            if not queue.empty and {'CurrentPlaybackOrder', 'TrackPlaybackOrder'}.issubset(queue.columns):
                self.Shuffle = 'On' if (queue['CurrentPlaybackOrder'] != queue['TrackPlaybackOrder']).any() else 'Off'

    def savePlaybackSettings(self):
        table = self.getTable('PlaybackSettings')
        settings = {'Shuffle': self.Shuffle, 'Repeat': self.Repeat}
        if len(table):
            table.update(settings)
        else:
            table.insert(settings)

    def restorePlayback(self):
        if self.playback_queue_loaded:
            return True
        try:
            # Do not let MPD continue playing automatically on startup.
            if self.mpd.is_playing():
                self.mpd.pause()
            self.setAudioPlayingStatus(False)
            queue = self.getCurrentPlaylist()
            current = self.getCurrentTrack()
            if queue.empty or current.empty:
                return False
            track = current.iloc[0]
            track_id = track['TrackId']
            if track_id not in queue['TrackId'].values:
                raise ValueError('Saved track is not in the saved queue')
            position = max(0, float(track.get('CurrentPosition', 0)))
            duration = float(track.get('DurationSeconds', 0))
            if duration > 0:
                position = min(position, max(0, duration - 1))
            self.mpd.shuffle_off()
            {'Off': self.setRepeatOff, 'On': self.setRepeatPlaylist,
             'One': self.setRepeatOne}[self.Repeat]()
            # The database queue is already sorted by CurrentPlaybackOrder.
            # Reuse MPD's queue if it matches, otherwise restore it unchanged.
            paths = []
            for track_id_in_queue in queue['TrackId']:
                row = self.getTrackFromDB(track_id_in_queue).iloc[0]
                paths.append(self.getMPDTrackPath(row['FileLocation'], row['FileName']))
            selected = list(queue['TrackId']).index(track_id)
            entries = self.mpd.get_playlist_entries()
            # A paused decoder may not yet be seekable. Keep audio muted
            # until the saved position has been restored and MPD is paused.
            queue_matches = [entry['file'] for entry in entries] == paths
            status = self.mpd.status()
            already_restored = (queue_matches and
                                status.get('song') == str(selected) and
                                status.get('state') == 'pause' and
                                abs(float(status.get('elapsed', 0)) - position) < 1.0)
            if not already_restored:
                volume = self.mpd.get_volume()
                if 0 <= volume <= 100:
                    self.mpd.set_volume(0)
                try:
                    if not queue_matches:
                        self.mpd.add_tracks(paths)
                    self.mpd.restore_position(selected, position)
                finally:
                    if 0 <= volume <= 100:
                        self.mpd.set_volume(volume)
            self.setAudioPlayingStatus(False)
            self.CurrentTrackId = track_id
            self.LastMPDFile = self.mpd.get_current_file()
            self.StartPlaybackPosition = 0
            self.playback_queue_loaded = True
            self.savePlaybackSettings()
            return True
        except Exception as error:
            print('Could not restore playback:', error)
            try:
                self.mpd.pause()
            except Exception:
                pass
            self.setAudioPlayingStatus(False)
            return False

    def NowPlayingScreenShow(self):
        # Opening the screen must not reload a running or paused queue.
        if not self.playback_queue_loaded and not self.restorePlayback():
            self.drawNowPlayingDirect()
            return
        self.LastMPDFile = self.mpd.get_current_file()
        self.StartPlaybackPosition = 0
        self.getAudioPlayingStatus()
        self.refreshNowPlayingDisplay()
        self.markDirty()

        
    def seekNowPlaying(self, seconds):
        # Seek within the current track without rebuilding the queue.
        if not self.playback_queue_loaded or self.CurrentTrackId is None:
            return
        try:
            status = self.mpd.status()
            state = status.get('state')
            if state not in ('play', 'pause'):
                return
            duration = float(status.get('duration', self.CurrentDurationSeconds))
            if duration <= 0:
                return
            elapsed = float(status.get('elapsed', 0))
            # Leave a small margin at the end to avoid seeking past the track.
            target = max(0.0, min(max(0.0, duration - 1.0), elapsed + seconds))
            if abs(target - elapsed) < 0.01:
                return
            self.mpd.seek_current(target)
            if state == 'pause' and self.mpd.is_playing():
                self.mpd.pause()
            self.getAudioPlayingStatus()
            self.StartPlaybackPosition = 0
            self.updateCurrentPosition()
        except Exception as error:
            print('Could not seek current track:', error)

    def NextTrackNowPlaying(self):
        self.nextTrack()
        self.LastMPDFile = self.mpd.get_current_file()
        self.updateCurrentTrackFromMPD()
        self.refreshNowPlayingDisplay()
        self.Play()
        
    def PreviousTrackNowPlaying(self):
        if self.getAdjustedCurrentPosition() >= 5:
            self.rewindTrack()
            self.resetCurrentPosition()
            return
    
        self.previousTrack()
        self.updateCurrentTrackFromMPD()
        self.refreshNowPlayingDisplay()
        self.Play()
    
    def updateCurrentTrackIfChanged(self):
        current_mpd_file = self.mpd.get_current_file()
        
        if current_mpd_file is None or current_mpd_file == '':
            return
    
        if current_mpd_file == self.LastMPDFile:
            return
    
        self.LastMPDFile = current_mpd_file
    
        self.updateCurrentTrackFromMPD()
        self.refreshNowPlayingDisplay()
    
    def updateCurrentPosition(self):
        self.updateCurrentTrackIfChanged()
        
        new_position = self.getAdjustedCurrentPosition()
    
        if new_position == self.CurrentPosition:
            return
    
        self.CurrentPosition = new_position
        self.CurrentPositionPercent = (self.CurrentPosition / self.CurrentDurationSeconds) * 100 if self.CurrentDurationSeconds > 0 else 0
        self.CurrentPositionFormat = self.formatTrackTime(self.CurrentPosition)
    
        self.updateCurrentTrack(self.CurrentTrackId, self.CurrentPosition)
    
        if self.CurrentScreen == 'NowPlaying':
            self.markPositionDirty()

    def resetCurrentPosition(self):
        self.CurrentPosition = 0
        self.CurrentPositionPercent = 0
        self.StartPlaybackPosition = 0
        self.CurrentPositionFormat = '00:00'
        self.updateCurrentTrack(self.CurrentTrackId, self.CurrentPosition)
        self.markDirty()
        

    def MainScreenHide(self):
        self.window_surface.blit(self.background, (0, 0))
        self.markDirty()
    
    def MainScreenShow(self):
        self.drawMainDirect()
        self.markDirty()
        
    def getAvailablePlaylists(self):
        dfDownloadedPlaylists = self.getDownloadedPlaylists()[['PlaylistId','Playlist']]
        return dfDownloadedPlaylists
        
    def getPlaylistTracks(self,  PlaylistId):
        sPlaylistId = PlaylistId
        dfTracks = self.getPlaylistTracksFromDB(sPlaylistId)
        return dfTracks
    
#    def getNextPlaylistIdTrackId(self):
#        return self.getNextPlaylistIdTrackId()
     
    def setNextTrack(self):
        sNextPlaylistId, sNextTrack = self.getNextPlaylistIdTrackId()
        if sNextPlaylistId != self.NextPlaylistId:
            self.NextPlaylistId = sNextPlaylistId
        self.NextTrackId = sNextTrack
        
#    def getPreviousPlaylistIdTrackId(self):
#        return self.getPreviousPlaylistIdTrackId()
        
    def setPreviousTrack(self):
        print(f'CurrentScreen:{self.CurrentScreen}')
        sNextPlaylistId, sNextTrack = self.getPreviousPlaylistIdTrackId()
        if sNextPlaylistId != self.NextPlaylistId:
            self.NextPlaylistId = sNextPlaylistId
        self.NextTrackId = sNextTrack
        
    def AvailablePlaylistsScreenHide(self):
        self.markDirty()

    def AvailablePlaylistsScreenShow(self):
        dfAvailablePlaylists = self.getDownloadedPlaylists()

        playlists = list(
            dfAvailablePlaylists["Playlist"]
        )

        self.ScreenNavigation["AvailablePlaylists"] = playlists

        self.drawAvailablePlaylistsDirect()

        
    def ArtistsScreenShow(self):
        dfArtists = self.getArtistsFromDB()
    
        artists = list(
            dfArtists["Artist"]
        )
    
        self.ScreenNavigation[
            "Artists"
        ] = artists
    
        self.drawArtistsDirect()
    
    def AlbumsScreenShow(self):
        dfAlbums = self.getAlbumsFromDB()
    
        albums = list(
            dfAlbums["Album"]
        )
    
        self.ScreenNavigation[
            "Albums"
        ] = albums
    
        self.drawAlbumsDirect()
    
    def ArtistAlbumsScreenShow(self):
        self.drawArtistAlbumsDirect()
        
    def GenresScreenShow(self):
        dfGenres = self.getGenresFromDB()
    
        genres = list(
            dfGenres["Genre"]
        )
    
        self.ScreenNavigation[
            "Genres"
        ] = genres
    
        self.drawGenresDirect()
    
    def ToolsScreenShow(self):
        self.drawToolsDirect()
    
    
    def ImportScreenShow(self):
        self.drawImportDirect()
    
    def ImportResultScreenShow(self):
        self.drawImportResultDirect()
    
    def PlaylistTracksScreenHide(self):
        self.markDirty()
        
    
    
    def PlaylistTracksScreenShow(self):
#        tracks = self.ScreenNavigation.get(
#            "PlaylistTracks",
#            []
#        )
    
        self.drawPlaylistTracksDirect()

    def getAdjustedCurrentPosition(self):
        return max(0, min(self.CurrentDurationSeconds,
                          round(self.getCurrentPosition())))

        
    def getCurrentDuration(self):
        return self.CurrentDurationSeconds
    
    def show(self, ScreenName):
        match ScreenName:
            case 'AvailablePlaylists':
                self.AvailablePlaylistsScreenShow()
            case 'Artists':
                self.ArtistsScreenShow()
            case 'Albums':
                self.AlbumsScreenShow()
            case 'ArtistAlbums':
                self.ArtistAlbumsScreenShow()
            case 'Genres':
                self.GenresScreenShow()
            case 'Main':
                self.MainScreenShow()
            case 'Music':
                self.MusicScreenShow()
            case 'NowPlaying':
                self.NowPlayingScreenShow()
            case 'PlaylistTracks':
                self.PlaylistTracksScreenShow()
            case 'Tools':
                self.ToolsScreenShow()
            case 'Import':
                self.ImportScreenShow()
            case 'ImportResult':
                self.ImportResultScreenShow()
            case _:
                pass

    def hide(self, ScreenName):
        match ScreenName:
            case 'AvailablePlaylists':
                self.AvailablePlaylistsScreenHide()
            case 'Main':
                self.MainScreenHide()
            case 'Music':
                self.MusicScreenHide()
            case 'NowPlaying':
                self.NowPlayingScreenHide()
            case 'PlaylistTracks':
                self.PlaylistTracksScreenHide()
            case _:
                pass
