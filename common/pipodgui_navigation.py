from common.pipodgui import piPodGUI
from common.input.rotary import RotaryEncoder
from common.library.music import MusicLibraryService
from common.library.youtubedownloader import YouTubeDownloader
   
class piPodGUINavigation(RotaryEncoder, piPodGUI):
    def __init__(self):
#        super().__init__()
        RotaryEncoder.__init__(self)
        piPodGUI.__init__(self)

        self.CurrentScreen = self.configuration.DefaultScreen
        self.CurrentScreenElement = self.configuration.DefaultElement
        self.CurrentScreenElementIndex = 0
        self.PreviousScreen = self.configuration.DefaultScreen
        self.PreviousScreenElement = self.configuration.DefaultElement
        self.ScreenReturnElement = {}
        self.browsing_tracks = None
        self.browsing_active_queue = False
        self.browsing_queue_id = None
        self.browsing_queue_name = None
        self.playback_origin = None
        self.browsing_artist = None
        self.encoder_seek_presses = {}
        
        self.restorePlayback()
        self.setMainScreenElementDefault()
        self.MainScreenShow()
    
    def setMainScreenElementDefault(self):
        if self.CurrentPlaylistId is None or self.CurrentTrackId is None:
            default_element = 'Music'
        else:
            default_element = 'NowPlaying'
    
        self.setCurrentScreenElement(
            'Main',
            default_element
        )
    
        self.markDirty()


 
    def setPlaylistNavigation(self):
        playlists = list(self.getDownloadedPlaylists(self.CurrentPlaylistId)['Title'])
#        print(f'playlists: {playlists}')
        self.ScreenNavigation['PlaylistTracks'] = playlists
        self.CurrentPlaylistIndex = self.getScreenElementIndex('AvailablePlaylists',  self.CurrentPlaylistInfo.iloc[0]['Playlist'])
        
    def setCurrentScreen(self,  ScreenName):
        # Check id Screen is a configured 
        if ScreenName in self.Screens:
            if ScreenName != self.CurrentScreen:
                self.encoder_seek_presses.clear()
            self.PreviousScreen = self.CurrentScreen
            self.CurrentScreen = ScreenName
        else:
            print('error setting currentScreen')
    
    def setCurrentScreenElement(self, ScreenName, ScreenElement):
        if (
            ScreenName in self.ScreenNavigation
            and ScreenElement in self.ScreenNavigation[ScreenName]
        ):
            self.setCurrentScreen(ScreenName)
    
            self.PreviousScreenElement = (
                self.CurrentScreenElement
            )
    
            self.CurrentScreenElement = ScreenElement
    
            self.CurrentScreenElementIndex = (
                self.ScreenNavigation[ScreenName].index(
                    ScreenElement
                )
            )
    
        else:
            print(
                'error setting currentScreenElement'
            )
            
    def getScreenElementIndex(self, Screen, ScreenElement):
        try:
            return self.ScreenNavigation[Screen].index(ScreenElement)
        except ValueError:
            return 0       
        
    def getCurrentScreenElementIndex(self):
        return self.CurrentScreenElementIndex
        
    def setScreenElementSelected(self, Element):
        self.CurrentScreenElement = Element
        self.markDirty()
        
    def setScreenElementUnselected(self, Element):
        self.markDirty()
        
    def NavigateUp(self, IndexCurrentElement):
        if IndexCurrentElement > 0:
            self.setScreenElementUnselected(
                self.CurrentScreenElement
            )
    
            self.CurrentScreenElementIndex -= 1
    
            self.CurrentScreenElement = (
                self.ScreenNavigation[
                    self.CurrentScreen
                ][self.CurrentScreenElementIndex]
            )
    
            self.setScreenElementSelected(
                self.CurrentScreenElement
            )

    def NavigateDown(self, IndexCurrentElement):
    
        lengthScreenNavigation = (
            len(
                self.ScreenNavigation[
                    self.CurrentScreen
                ]
            ) - 1
        )
    
        if IndexCurrentElement < lengthScreenNavigation:
            self.setScreenElementUnselected(
                self.CurrentScreenElement
            )
    
            self.CurrentScreenElementIndex += 1
    
            self.CurrentScreenElement = (
                self.ScreenNavigation[
                    self.CurrentScreen
                ][self.CurrentScreenElementIndex]
            )
    
            self.setScreenElementSelected(
                self.CurrentScreenElement
            )
        
    def selectMainScreenElement(self):
        """
        Handle selection behavior for the Main screen.
        """

        self.navigationPath.append('Main')

        match self.CurrentScreenElement:
            case 'NowPlaying':
#                print("1: selecting NowPlaying")
                self.setCurrentScreenElement('NowPlaying', 'Play/Pause')
#                print("2: CurrentScreen =", self.CurrentScreen)
#                print("3: CurrentScreenElement =", self.CurrentScreenElement)
                self.MainScreenHide()
#                print("4: Main hidden")
                self.NowPlayingScreenShow()
#                print("5: NowPlayingScreenShow finished")
                self.setScreenElementSelected(self.CurrentScreenElement)
#                print("6: selection finished")

            case 'Music':
                self.setCurrentScreenElement('Music', 'AvailablePlaylists')
                self.MainScreenHide()
                self.MusicScreenShow()

            case 'OTR':
                pass

            case 'Audiobooks':
                pass

            case 'Games':
                pass

            case 'Tools':
                items = self.ScreenNavigation.get(
                    "Tools",
                    []
                )
            
                if len(items) == 0:
                    return
            
                self.setCurrentScreenElement(
                    "Tools",
                    items[0]
                )
            
                self.MainScreenHide()
                self.ToolsScreenShow()
            
                self.setScreenElementSelected(
                    self.CurrentScreenElement
                )
    
    def selectToolsScreenElement(self):
        self.navigationPath.append('Tools')
    
        selectedItem = self.CurrentScreenElement
    
        self.ScreenReturnElement[
            "Tools"
        ] = selectedItem
    
        match selectedItem:
            case 'Import':
                items = self.ScreenNavigation.get(
                    "Import",
                    []
                )
    
                if len(items) == 0:
                    return
    
                self.setCurrentScreenElement(
                    "Import",
                    items[0]
                )
    
                self.ImportScreenShow()
    
                self.setScreenElementSelected(
                    self.CurrentScreenElement
                )
            case 'Download':
            
                self.setCurrentScreenElement(
                    'Download',
                    'YouTube Playlist'
                )
            
                self.DownloadScreenShow()
            
                self.setScreenElementSelected(
                    self.CurrentScreenElement
                )
            
                self.markDirty()
    def selectImportScreenElement(self):
        selectedItem = self.CurrentScreenElement
    
        self.ScreenReturnElement[
            "Import"
        ] = selectedItem
    
        match selectedItem:
            case 'Music':
                print("Starting local music import...")
    
                music_library = MusicLibraryService()
                result = music_library.import_music()
    
                print("Local music import finished.")
                print("Imported:", result["imported"])
                print("Skipped:", result["skipped"])
                print("Errors:", result["errors"])
    
                self.ImportResult = result
    
                self.navigationPath.append('Import')
    
                self.setCurrentScreenElement(
                    "ImportResult",
                    "Back"
                )
    
                self.ImportResultScreenShow()
    
                self.setScreenElementSelected(
                    self.CurrentScreenElement
                )
    
                self.markDirty()
    
    def selectMusicScreenElement(self):
        """
        Handle selection behavior for the Music screen.
        """

        self.navigationPath.append('Music')
        self.ScreenReturnElement[
            "Music"
        ] = self.CurrentScreenElement

        match self.CurrentScreenElement:
            case 'AvailablePlaylists':
#                print(f"self.CurrentPlaylistInfo: {self.CurrentPlaylistInfo},  {type(self.CurrentPlaylistInfo)}")

                playlists = list(self.getAvailablePlaylists()['Playlist'])
                if not playlists:
                    return
                self.ScreenNavigation['AvailablePlaylists'] = playlists
                playlistIndex = 0
                if self.CurrentPlaylistInfo is not None and not self.CurrentPlaylistInfo.empty:
                    playlistIndex = self.getScreenElementIndex(
                        'AvailablePlaylists', self.CurrentPlaylistInfo.iloc[0]['Playlist'])

                self.setCurrentScreenElement(
                    'AvailablePlaylists',
                    playlists[playlistIndex]
                )

                self.MusicScreenHide()
                self.AvailablePlaylistsScreenShow()
                self.setScreenElementSelected(
                    self.ScreenNavigation[self.CurrentScreen][self.getCurrentScreenElementIndex()]
                )

            case 'Albums':
                albums = list(
                    self.getAlbumsFromDB()["Album"]
                )
            
                self.ScreenNavigation[
                    "Albums"
                ] = albums
            
                if len(albums) == 0:
                    return
            
                self.setCurrentScreenElement(
                    "Albums",
                    albums[0]
                )
            
                self.MusicScreenHide()
                self.AlbumsScreenShow()
                self.setScreenElementSelected(
                    self.CurrentScreenElement
                )

            case 'Artists':
                artists = list(
                    self.getArtistsFromDB()["Artist"]
                )
            
                self.ScreenNavigation[
                    "Artists"
                ] = artists
            
                if len(artists) == 0:
                    return
            
                self.setCurrentScreenElement(
                    "Artists",
                    artists[0]
                )
            
                self.MusicScreenHide()
                self.ArtistsScreenShow()
                self.setScreenElementSelected(
                    self.CurrentScreenElement
                )

            case 'Genres':
                genres = list(
                    self.getGenresFromDB()["Genre"]
                )
            
                self.ScreenNavigation[
                    "Genres"
                ] = genres
            
                if len(genres) == 0:
                    return
            
                self.setCurrentScreenElement(
                    "Genres",
                    genres[0]
                )
            
                self.MusicScreenHide()
                self.GenresScreenShow()
                self.setScreenElementSelected(
                    self.CurrentScreenElement
                )

            case _:
                pass
    
    def selectDownloadScreenElement(self):
        selectedItem = self.CurrentScreenElement
    
        match selectedItem:
            case 'YouTube Playlist':
                downloader = YouTubeDownloader()
    
                playlists = downloader.getLibraryPlaylistsFromYouTube()
    
                if len(playlists) == 0:
                    print("No YouTube playlists found.")
                    return
    
                self.YouTubePlaylists = playlists
    
                playlist_titles = [
                    playlist['title']
                    for playlist in playlists
                ]
    
                self.ScreenNavigation[
                    "YouTubePlaylists"
                ] = playlist_titles
    
                self.navigationPath.append(
                    'Download'
                )
    
                self.setCurrentScreenElement(
                    "YouTubePlaylists",
                    playlist_titles[0]
                )
    
                self.YouTubePlaylistsScreenShow()
    
                self.setScreenElementSelected(
                    self.CurrentScreenElement
                )
    
                self.markDirty()
    
    def selectAvailablePlaylist(self):
        selectedPlaylist = self.CurrentScreenElement
        selectedPlaylistId = self.getPlaylistIdbyNamefromDB(selectedPlaylist)
        dfTracks = self.getSelectedPlaylistTracksFromDB(selectedPlaylistId)
        if dfTracks.empty:
            return
        self.navigationPath.append('AvailablePlaylists')
        self.ScreenReturnElement['AvailablePlaylists'] = selectedPlaylist
        self.openTrackList(dfTracks, selectedPlaylistId, selectedPlaylist)

    
    def selectArtist(self):
        self.navigationPath.append('Artists')
    
        selectedArtist = self.CurrentScreenElement

        self.ScreenReturnElement[
            "Artists"
        ] = selectedArtist

        self.browsing_artist = selectedArtist
        
        dfAlbums = self.getAlbumsByArtistFromDB(
            selectedArtist
        )
    
        albums = ["All Tracks"]
    
        if not dfAlbums.empty:
            albums.extend(
                list(dfAlbums["Album"])
            )
    
        self.ScreenNavigation[
            "ArtistAlbums"
        ] = albums
    
        self.setCurrentScreenElement(
            "ArtistAlbums",
            albums[0]
        )
    
        self.ArtistAlbumsScreenShow()
    
        self.setScreenElementSelected(
            self.CurrentScreenElement
        )
    
    def openTrackList(self, dfTracks, queue_id, queue_name):
        if dfTracks.empty:
            return
        self.browsing_tracks = dfTracks.reset_index(drop=True).copy()
        self.browsing_active_queue = False
        self.browsing_queue_id = queue_id
        self.browsing_queue_name = queue_name
        tracks = list(self.browsing_tracks['Title'])
        self.ScreenNavigation['PlaylistTracks'] = tracks
        self.list_first_visible['PlaylistTracks'] = 0
        self.setCurrentScreenElement('PlaylistTracks', tracks[0])
        self.PlaylistTracksScreenShow()
        self.setScreenElementSelected(self.CurrentScreenElement)

    
    def selectAlbum(self):
        self.navigationPath.append('Albums')
    
        selectedAlbum = self.CurrentScreenElement

        self.ScreenReturnElement[
            "Albums"
        ] = selectedAlbum
    
        dfTracks = self.getTracksByAlbumFromDB(
            selectedAlbum
        )
    
        if dfTracks.empty:
            return
    
        album_id = dfTracks.iloc[0]['AlbumId']
    
        queue_id = "album:" + str(album_id)
    
        self.openTrackList(
            dfTracks,
            queue_id,
            selectedAlbum
        )
    
    def selectArtistAlbum(self):
        self.navigationPath.append('ArtistAlbums')
    
        selectedItem = self.CurrentScreenElement

        self.ScreenReturnElement[
            "ArtistAlbums"
        ] = selectedItem
    
        if selectedItem == "All Tracks":
            dfTracks = self.getTracksByArtistFromDB(
                self.browsing_artist
            )
    
            queue_id = "artist:" + self.browsing_artist
            queue_name = self.browsing_artist
    
        else:
            dfTracks = self.getTracksByArtistAndAlbumFromDB(
                self.browsing_artist,
                selectedItem
            )
    
            if dfTracks.empty:
                return
    
            album_id = dfTracks.iloc[0]["AlbumId"]
    
            queue_id = "album:" + str(album_id)
            queue_name = selectedItem
    
        self.openTrackList(
            dfTracks,
            queue_id,
            queue_name
        )
        
    def selectGenre(self):
        self.navigationPath.append('Genres')
    
        selectedGenre = self.CurrentScreenElement

        self.ScreenReturnElement[
            "Genres"
        ] = selectedGenre
    
        dfTracks = self.getTracksByGenreFromDB(
            selectedGenre
        )
    
        queue_id = "genre:" + selectedGenre
    
        self.openTrackList(
            dfTracks,
            queue_id,
            selectedGenre
        )
    
    def selectPlaylistTrack(self):
        if self.browsing_tracks is None or self.browsing_tracks.empty:
            return
        index = self.CurrentScreenElementIndex
        selectedTrackId = self.browsing_tracks.iloc[index]['TrackId']
        # Compare against MPD, not a possibly stale screen title or DB record.
        current_file = self.mpd.get_current_file()
        same_track = (self.getAudioPlayingStatus() and
                      self.getTrackIdFromMPDPath(current_file) == selectedTrackId)
        if not same_track:
            if self.browsing_active_queue and self.playback_queue_loaded:
                # Selecting from the active queue must retain its existing order.
                queue = self.getCurrentPlaylist().reset_index(drop=True)
                matches = queue.index[queue['TrackId'] == selectedTrackId].tolist()
                if not matches:
                    return
                self.mpd.play_position(matches[0])
                self.mpd.pause()
                self.setAudioPlayingStatus(False)
                self.setSelectedTrack(selectedTrackId)
            else:
                shuffle_enabled = self.Shuffle == 'On'
                self.setCurrentTrackList(self.browsing_tracks,
                                         self.browsing_queue_id,
                                         self.browsing_queue_name)
                self.setSelectedTrack(selectedTrackId)
                self.setTrackList(self.getCurrentPlaylist(), selectedTrackId)
                self.playback_queue_loaded = True
                self.playback_origin = {
                    'tracks': self.browsing_tracks.copy(),
                    'queue_id': self.browsing_queue_id,
                    'queue_name': self.browsing_queue_name,
                    'path': self.navigationPath.copy(),
                    'return_elements': self.ScreenReturnElement.copy(),
                    'artist': self.browsing_artist,
                    'artist_albums': list(self.ScreenNavigation.get('ArtistAlbums', [])),
                    'index': index,
                }
                if shuffle_enabled:
                    self.Shuffle = 'Off'
                    self.ShuffleOn()
            self.LastMPDFile = self.mpd.get_current_file()
        self.navigationPath.append('PlaylistTracks')
        self.setCurrentScreenElement('NowPlaying', 'Play/Pause')
        self.PlaylistTracksScreenHide()
        self.NowPlayingScreenShow()
        self.setScreenElementSelected(self.CurrentScreenElement)

    
    def selectYouTubePlaylist(self):
        selected_title = self.CurrentScreenElement
    
        selected_playlist = None
    
        for playlist in self.YouTubePlaylists:
            if playlist['title'] == selected_title:
                selected_playlist = playlist
                break
    
        if selected_playlist is None:
            print(
                "Could not find YouTube playlist:",
                selected_title
            )
            return
    
        playlist_id = selected_playlist['id']
    
        print(
            "Downloading YouTube playlist:",
            selected_title
        )
    
        downloader = YouTubeDownloader()
    
        downloader.downloadPlaylistFromYouTube(
            playlist_id
        )
    
        print(
            "YouTube playlist download finished:",
            selected_title
        )
    
    def hideCurrentScreen(self):
        """
        Hide whichever screen is currently active.
    
        This keeps screen-hiding behavior in one place and reuses the existing
        generic hide(ScreenName) method from piPodGUI.
        """
    
        self.hide(self.CurrentScreen)
        
    def showMusicFromBack(self):
        return_element = self.ScreenReturnElement.get(
            "Music",
            "AvailablePlaylists"
        )
    
        self.setCurrentScreenElement(
            'Music',
            return_element
        )
    
        self.MusicScreenShow()

    def showDirectListFromBack(
        self,
        screen_name,
        items,
        show_method
    ):
        self.ScreenNavigation[
            screen_name
        ] = items
    
        if len(items) == 0:
            return
    
        return_item = self.ScreenReturnElement.get(
            screen_name,
            items[0]
        )
    
        if return_item not in items:
            return_item = items[0]
    
        self.setCurrentScreenElement(
            screen_name,
            return_item
        )
    
        show_method()
    
        self.setScreenElementSelected(
            self.CurrentScreenElement
        )

    def showArtistsFromBack(self):
        artists = list(
            self.getArtistsFromDB()["Artist"]
        )
    
        self.showDirectListFromBack(
            "Artists",
            artists,
            self.ArtistsScreenShow
        )

    def showAlbumsFromBack(self):
        albums = list(
            self.getAlbumsFromDB()["Album"]
        )
    
        self.showDirectListFromBack(
            "Albums",
            albums,
            self.AlbumsScreenShow
        )

    def showArtistAlbumsFromBack(self):
        items = self.ScreenNavigation.get(
            "ArtistAlbums",
            []
        )
    
        self.showDirectListFromBack(
            "ArtistAlbums",
            items,
            self.ArtistAlbumsScreenShow
        )

    def showGenresFromBack(self):
        genres = list(
            self.getGenresFromDB()["Genre"]
        )
    
        self.showDirectListFromBack(
            "Genres",
            genres,
            self.GenresScreenShow
        )

    def showToolsFromBack(self):
        items = self.ScreenNavigation.get(
            "Tools",
            []
        )
    
        self.showDirectListFromBack(
            "Tools",
            items,
            self.ToolsScreenShow
        )
    
    def displayButtonPressed(self, button):
        if button == 1:
            self.goHome()
        elif button == 2:
            if self.CurrentScreen != 'Main':
                self.goBack()
        elif button == 3 and self.CurrentScreen != 'NowPlaying':
            # Use the existing Now Playing entry point without changing playback.
            if self.CurrentTrackId is None:
                return
            self.goHome()
            self.setCurrentScreenElement('Main', 'NowPlaying')
            self.selectMainScreenElement()
        # Info and Lock are deliberately inactive for now.

    def goHome(self):
        """
        Return to the Main screen from the current screen.

        This centralizes Home behavior so UI buttons and future hardware
        shortcuts can use the same path.
        """

        self.setScreenElementUnselected(self.CurrentScreenElement)
        self.hideCurrentScreen()

        self.navigationPath.clear()
        self.setCurrentScreen('Main')
        self.MainScreenShow()
        self.setMainScreenElementDefault()
        
    def showAvailablePlaylistsFromBack(self):
        playlists = list(self.getAvailablePlaylists()['Playlist'])
        self.showDirectListFromBack('AvailablePlaylists', playlists,
                                    self.AvailablePlaylistsScreenShow)


    def showPlaylistTracksFromBack(self):
        tracks = self.ScreenNavigation.get(
            "PlaylistTracks",
            []
        )
    
        if len(tracks) == 0:
            tracks = list(
                self.getPlaylistTracks(
                    self.CurrentPlaylistId
                )["Title"]
            )
    
            self.ScreenNavigation[
                "PlaylistTracks"
            ] = tracks
    
        if len(tracks) == 0:
            return
    
        self.setCurrentScreenElement(
            "PlaylistTracks",
            tracks[0]
        )
    
        self.drawPlaylistTracksDirect()
    
    def goBack(self):
        """
        Return to the previous screen using navigationPath.

        This centralizes Back behavior so the Now Playing Back button and
        future rotary Left button can use the same path.
        """

#        print("Back from screen:", self.CurrentScreen)
#        print("navigationPath before back:", self.navigationPath)

        if self.CurrentScreen == 'NowPlaying' and self.playback_origin is not None:
            origin = self.playback_origin
            self.navigationPath = origin['path'].copy()
            self.ScreenReturnElement = origin['return_elements'].copy()
            self.browsing_artist = origin['artist']
            self.ScreenNavigation['ArtistAlbums'] = origin['artist_albums'].copy()
            self.NowPlayingScreenHide()
            # Only the return from Now Playing displays the active playback order.
            tracks = self.getCurrentPlaylist()
            if tracks.empty:
                tracks = origin['tracks']
            self.openTrackList(tracks, origin['queue_id'], origin['queue_name'])
            self.browsing_active_queue = True
            # Highlight the current track if it advanced since selection.
            matches = self.browsing_tracks.index[
                self.browsing_tracks['TrackId'] == self.CurrentTrackId].tolist()
            index = matches[0] if matches else origin['index']
            self.CurrentScreenElementIndex = index
            self.CurrentScreenElement = self.ScreenNavigation['PlaylistTracks'][index]
            self.drawPlaylistTracksDirect()
            return

        if len(self.navigationPath) == 0:
            print("No previous screen. Staying on current screen.")
            return

        previous_screen = self.navigationPath.pop()

        self.setScreenElementUnselected(self.CurrentScreenElement)
        self.hideCurrentScreen()
        
        match previous_screen:
            case 'Main':
                return_element = self.ScreenReturnElement.get(
                    "Main",
                    self.CurrentScreen
                )

                self.setCurrentScreenElement(
                    'Main',
                    return_element
                )

                self.MainScreenShow()

            case 'Music':
                self.showMusicFromBack()

            case 'AvailablePlaylists':
                self.showAvailablePlaylistsFromBack()

            case 'PlaylistTracks':
                self.showPlaylistTracksFromBack()
            
            case 'Albums':
                self.showAlbumsFromBack()
                
            case 'Artists':
                self.showArtistsFromBack()
            
            case 'ArtistAlbums':
                self.showArtistAlbumsFromBack()
                    
            case 'Genres':
                self.showGenresFromBack()    
                
            case 'Tools':
                self.showToolsFromBack()
            case 'Import':
                self.showDirectListFromBack('Import', self.ScreenNavigation.get('Import', []), self.ImportScreenShow)
            case 'Download':
                self.showDirectListFromBack('Download', self.ScreenNavigation.get('Download', []), self.DownloadScreenShow)
                
            case _:
                print("Back target not implemented:", previous_screen)

#        print("navigationPath after back:", self.navigationPath)
        
    def selectNowPlayingElement(self):
        """
        Handle selection behavior for the Now Playing screen.
        """

        match self.CurrentScreenElement:
            case 'Play/Pause':
                if self.AudioPlaying == True:
                    self.Pause()
                else:
                    self.Play()

            case 'Forward':
                self.NextTrackNowPlaying()

            case 'Rewind':
                self.PreviousTrackNowPlaying()

            case 'Repeat':
                match self.Repeat:
                    case 'Off':
                        self.RepeatOn()
                    case 'On':
                        self.RepeatOne()
                    case 'One':
                        self.RepeatOff()

            case 'Shuffle':
                match self.Shuffle:
                    case 'Off':
                        self.ShuffleOn()
                    case 'On':
                        self.ShuffleOff()

            case 'Back':
                self.goBack()

            case 'Home':
                self.goHome()
            
            case 'ImportResult':
                self.goBack()
            
            case 'Tools':
                self.selectToolsScreenElement()
                
            case _:
                pass
    
    def Select(self):
        match self.CurrentScreen:
            case 'Main':
                self.selectMainScreenElement()
            case 'NowPlaying':
                self.selectNowPlayingElement()
            case 'Music':
                self.selectMusicScreenElement()
            case 'AvailablePlaylists':
                self.selectAvailablePlaylist()
            case 'PlaylistTracks':
                self.selectPlaylistTrack()
            case 'Artists':
                self.selectArtist()
            case 'ArtistAlbums':
                self.selectArtistAlbum()
            case 'Albums':
                self.selectAlbum()
            case 'Genres':
                self.selectGenre()
            case 'Tools':
                self.selectToolsScreenElement()
            case 'Import':
                self.selectImportScreenElement()
            case 'Download':
                self.selectDownloadScreenElement()
            case 'YouTubePlaylists':
                self.selectYouTubePlaylist()
                
    def EncoderNavigation(self, EncoderActivity):
#        print(f'EncoderActivity: {EncoderActivity}')
#        print(f'CurrentScreenElement: {self.CurrentScreenElement}')
        control = next(iter(EncoderActivity))
        controlAction = EncoderActivity[control]
        indexCurrentElement = (self.CurrentScreenElementIndex)
#        print(f'indexCurrentElement: {indexCurrentElement}') 
        
#        print(f'lengthScreenNavigation: {lengthScreenNavigation}')
        match control:
            case 'Wheel':
                match controlAction:
                    case 'Up':
                        self.NavigateUp(indexCurrentElement)
                    case 'Down':
                        self.NavigateDown(indexCurrentElement)
            case 'Select':
                match controlAction:
                    case 'Release':
                        self.Select()
                    case 'Press':
                        pass
            case 'Up':
                match controlAction:
                    case 'Release':
                        self.NavigateUp(indexCurrentElement)
                    case 'Press':
                        pass
                
            case 'Down':
                match controlAction:
                    case 'Release':
                        self.NavigateDown(indexCurrentElement)
                    case 'Press':
                        pass
                
            case 'Left' | 'Right':
                if controlAction == 'Press':
                    self.encoder_seek_presses[control] = {
                        'screen': self.CurrentScreen, 'held': False
                    }
                elif controlAction == 'Hold':
                    press = self.encoder_seek_presses.get(control)
                    if press and press['screen'] == 'NowPlaying' and self.CurrentScreen == 'NowPlaying':
                        press['held'] = True
                        self.seekNowPlaying(-5 if control == 'Left' else 5)
                elif controlAction == 'Release':
                    press = self.encoder_seek_presses.pop(control, None)
                    if not press or press['screen'] != self.CurrentScreen or press['held']:
                        return
                    if self.CurrentScreen == 'NowPlaying':
                        if control == 'Left':
                            self.PreviousTrackNowPlaying()
                        else:
                            self.NextTrackNowPlaying()
                    elif control == 'Left':
                        self.goBack()
                    else:
                        self.Select()
