piPod — Current Development Backlog
1. Current issues
- [x] Playback restoration: Fix MPD seekcur: Not seekable error.
- [x] Battery indicator: Investigate why it has returned to ?.
- [ ] Battery calibration: Improve voltage-to-percentage estimation.
- [ ] YouTube downloader: Verify successful completion of full playlist download following the filesystem naming fix.
- [ ] YouTube downloader: Revisit yt-dlp/Deno JavaScript warnings if downloads begin failing.
2. Complete music player functionality
- [ ] Restore current track and playback position after restart.
- [ ] Persist Shuffle and Repeat settings.
- [ ] Persist playback navigation origin.
- [ ] Refine Now Playing screen appearance and layout.
- [ ] Implement scrolling for long track, artist and album names.
- [ ] Implement Info button for artist and album information, potentially using Wikipedia.
- [ ] Verify overall music player stability.
3. Old Time Radio (OTR) — Next major development phase
- [ ] Design database structure.
- [ ] Implement OTR import and file organization.
- [ ] Implement series and episode navigation.
- [ ] Design OTR Now Playing screen.
- [ ] Implement playback position persistence.
- [ ] Refine seeking controls for longer recordings.
USB file transfer — During OTR development
- [ ] Configure Raspberry Pi USB gadget mode.
- [ ] Allow piPod to appear as a USB storage device.
- [ ] Provide access to a dedicated import area.
- [ ] Retain Wi-Fi transfer as an alternative.
4. Audiobooks
- [ ] Design database structure.
- [ ] Implement audiobook import and organization.
- [ ] Implement author, book and chapter navigation.
- [ ] Design audiobook Now Playing screen.
- [ ] Implement playback position and chapter persistence.
- [ ] Refine seeking controls.
5. Playlist creation through imports
- [ ] Evaluate M3U/M3U8 and metadata-based CSV formats.
- [ ] Integrate with Tools → Import.
- [ ] Implement shared metadata matching engine.
  - Music: Artist, album, track.
  - OTR: Series, episode, broadcast date.
  - Audiobooks: Author, book, chapter.
- [ ] Attempt exact matching before fuzzy matching.
- [ ] Provide verification of uncertain matches.
- [ ] Report unmatched entries.
- [ ] Preserve playlist order without duplicating audio files.
6. Backlight and power management — Deferred
- [ ] Investigate GPIO12 voltage drop to approximately 2 V when connected to PiTFT backlight control.
- [ ] Complete GPIO18-to-GPIO12 backlight remapping.
- [ ] Implement brightness control.
- [ ] Implement automatic screen timeout.
- [ ] Implement Lock button functionality.
- [ ] Evaluate battery runtime.
7. Hardware and enclosure
- [ ] Test updated PCBs.
- [ ] Complete hardware integration and verification.
- [ ] Verify headphone amplifier performance.
- [ ] Finalize TPU button strip dimensions and fit.
- [ ] Design and print final portable enclosure.
8. General UI and configuration improvements
- [ ] Standardize fonts across screens.
- [ ] Improve selection highlight sizing for long text.
- [ ] Review theme flexibility and consistency.
- [ ] Redesign configuration file for shared audio structure.
- [ ] Remove Games from the Main menu.
9. Application-wide diagnostic logging
- [ ] Timestamped log entries with severity levels (INFO, WARNING, ERROR, DEBUG).
- [ ] Exception details and full stack traces.
- [ ] Significant playback, navigation, import and download events.
- [ ] Hardware and MPD communication errors.
- [ ] Persistent logs that survive application crashes and reboots.
- [ ] Automatic log rotation to prevent filling the SD card.
- [ ] Configurable logging verbosity
10. Low-priority enhancements
- [ ] YouTube downloader progress screen.
  - Overall playlist progress.
  - Current artist and track.
  - Download and conversion status.
  - Completed, skipped and failed counts.
  - Cancellation.
- [ ] Optional background downloading with normal piPod operation.
- [ ] Bluetooth headphone support.
- [ ] Potential podcast support.
11. Post-v1.0
- [ ] Review and refactor code for maintainability.
- [ ] Update architecture and hardware documentation.
- [ ] Clean up obsolete code.