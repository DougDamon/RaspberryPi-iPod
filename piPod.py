from time import monotonic
from common.hardware.battery import BatteryMonitor
from gpiozero import Button
from common.config.settings import ConfigService
import common.pipodgui_navigation as piPodGUI

from common.library.music_database import MusicDB

configuration = ConfigService()

musicDB = MusicDB()

# Side volume buttons.
# Each button connects its GPIO pin to ground when pressed.
volumeUpButton = Button(20, pull_up=True, bounce_time=0.05)
volumeDownButton = Button(26, pull_up=True, bounce_time=0.05)

# PiTFT display buttons.
displayButton1 = Button(16, pull_up=True, bounce_time=0.05)
displayButton2 = Button(22, pull_up=True, bounce_time=0.05)
displayButton3 = Button(23, pull_up=True, bounce_time=0.05)
displayButton4 = Button(27, pull_up=True, bounce_time=0.05)

volume_direction = 0
volume_repeat_at = 0.0
volume_hold_delay = 0.5
volume_repeat_interval = 0.25

displayButton1WasPressed = False
displayButton2WasPressed = False
displayButton3WasPressed = False
displayButton4WasPressed = False



is_running = True

piPodGUI = piPodGUI.piPodGUINavigation()
clock = piPodGUI.getClock()
battery_monitor = BatteryMonitor()

# Music
currentPosition = 0

CurrentPlaylistId = None
CurrentTrackId = None
NextTrackSet = False



# UI Navigation
#MainScreenUIElements = {'NowPlaying' : 1 ,  'Music' : 2,  'OTR' : 3, 'Audiobooks' : 4, 'Games' :  5,  'Management' : 6}
while is_running:
    clock.tick(60)
    battery_reading = battery_monitor.poll()
    if battery_reading is not None:
        piPodGUI.setBatteryStatus(*battery_reading)
    encoderActivity = piPodGUI.getEncoderActivity()
    if encoderActivity != None:
        piPodGUI.EncoderNavigation(encoderActivity)

    # Side volume buttons: immediate step, then repeat while held.
    up_pressed = volumeUpButton.is_pressed
    down_pressed = volumeDownButton.is_pressed
    direction = int(up_pressed) - int(down_pressed)
    now = monotonic()

    if direction != volume_direction:
        if volume_direction:
            piPodGUI.saveVolume()
        volume_direction = direction
        if direction:
            if direction > 0:
                piPodGUI.VolumeUp()
            else:
                piPodGUI.VolumeDown()
            volume_repeat_at = now + volume_hold_delay
    elif direction and now >= volume_repeat_at:
        if direction > 0:
            piPodGUI.VolumeUp()
        else:
            piPodGUI.VolumeDown()
        volume_repeat_at = monotonic() + volume_repeat_interval

    # PiTFT Button 1 - GPIO16
    displayButton1IsPressed = displayButton1.is_pressed
    
    if displayButton1IsPressed and not displayButton1WasPressed:
        piPodGUI.displayButtonPressed(1)
    
    displayButton1WasPressed = displayButton1IsPressed
    
    
    # PiTFT Button 2 - GPIO22
    displayButton2IsPressed = displayButton2.is_pressed
    
    if displayButton2IsPressed and not displayButton2WasPressed:
        piPodGUI.displayButtonPressed(2)
    
    displayButton2WasPressed = displayButton2IsPressed
    
    
    # PiTFT Button 3 - GPIO23
    displayButton3IsPressed = displayButton3.is_pressed
    
    if displayButton3IsPressed and not displayButton3WasPressed:
        piPodGUI.displayButtonPressed(3)
    
    displayButton3WasPressed = displayButton3IsPressed
    
    
    # PiTFT Button 4 - GPIO27
    displayButton4IsPressed = displayButton4.is_pressed
    
    if displayButton4IsPressed and not displayButton4WasPressed:
        piPodGUI.displayButtonPressed(4)
    
    displayButton4WasPressed = displayButton4IsPressed    
        
    for event in piPodGUI.getEvent():
        match event.type:
            case piPodGUI.QUIT:
                is_running = False
            case piPodGUI.MUSIC_END:
                piPodGUI.NextTrackNowPlaying()

    if piPodGUI.AudioPlaying:
        piPodGUI.updateCurrentPosition()

    if piPodGUI.CurrentScreen == "NowPlaying":
        if piPodGUI.isDirty():
            piPodGUI.drawNowPlayingDirect()
        elif piPodGUI.isPositionDirty():
                piPodGUI.drawCurrentPosition()
    
    
    elif piPodGUI.CurrentScreen == "Main":  
        if piPodGUI.isDirty():
            piPodGUI.drawMainDirect()
    
    elif piPodGUI.CurrentScreen == "Music":
        if piPodGUI.isDirty():
            piPodGUI.drawMusicDirect()
            
    elif piPodGUI.CurrentScreen == "AvailablePlaylists":
        if piPodGUI.isDirty():
            piPodGUI.drawAvailablePlaylistsDirect()
    
    
    elif piPodGUI.CurrentScreen == "PlaylistTracks":
        if piPodGUI.isDirty():
            piPodGUI.drawPlaylistTracksDirect()
            
    elif piPodGUI.CurrentScreen == "Download":
        if piPodGUI.isDirty():
            piPodGUI.drawDownloadDirect()
            
    elif piPodGUI.CurrentScreen == "YouTubePlaylists":
        if piPodGUI.isDirty():
            piPodGUI.drawYouTubePlaylistsDirect()
    
    elif piPodGUI.CurrentScreen == "Artists":
        if piPodGUI.isDirty():
            piPodGUI.drawArtistsDirect()
    
    elif piPodGUI.CurrentScreen == "Albums":
        if piPodGUI.isDirty():
            piPodGUI.drawAlbumsDirect()
            
    elif piPodGUI.CurrentScreen == "ArtistAlbums":
        if piPodGUI.isDirty():
            piPodGUI.drawArtistAlbumsDirect()
            
    elif piPodGUI.CurrentScreen == "Genres":
        if piPodGUI.isDirty():
            piPodGUI.drawGenresDirect()    
    
    elif piPodGUI.CurrentScreen == "Tools":
        if piPodGUI.isDirty():
            piPodGUI.drawToolsDirect()

    elif piPodGUI.CurrentScreen == "Import":
        if piPodGUI.isDirty():
            piPodGUI.drawImportDirect()
    
    elif piPodGUI.CurrentScreen == "ImportResult":
        if piPodGUI.isDirty():
            piPodGUI.drawImportResultDirect()

    else:
        if piPodGUI.isDirty():
            piPodGUI.window_surface.fill(piPodGUI.ui_background)
            piPodGUI.updateDisplay()
            piPodGUI.clearDirty()
            piPodGUI.clearPositionDirty()
     
battery_monitor.close()
piPodGUI.saveVolume()
volumeUpButton.close()
volumeDownButton.close()

displayButton1.close()
displayButton2.close()
displayButton3.close()
displayButton4.close()

piPodGUI.quit()
