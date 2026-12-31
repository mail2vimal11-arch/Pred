# Predator System - Audio Recorder
# Version 1.0.0
# Recording audio from device microphone

import sounddevice as sd
import soundfile as sf
import os
import uuid
from datetime import datetime

class AudioRecorder:
    """Audio recorder for Predator System"""
    
    def __init__(self, default_format: str = "wav", 
                 default_sample_rate: int = 44100,
                 default_channels: int = 1):
        self.default_format = default_format
        self.default_sample_rate = default_sample_rate
        self.default_channels = default_channels
        self.current_device = None
        self.current_recording = None
        self.recording_path = None
    
    def start(self, device_id: str, output_path: str = None,
              format: str = None, sample_rate: int = None,
              channels: int = None) -> dict:
        """
        Start recording audio
        
        Args:
            device_id: Device ID
            output_path: Output file path
            format: Audio format
            sample_rate: Sample rate
            channels: Number of channels
            
        Returns:
            dict: Recording status
        """
        # Set defaults
        fmt = format or self.default_format
        sr = sample_rate or self.default_sample_rate
        ch = channels or self.default_channels
        
        # Generate output path
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            ext = "wav" if fmt == "wav" else "mp3" if fmt == "mp3" else "flac"
            self.recording_path = f"/tmp/predator_audio_{device_id}_{timestamp}.{ext}"
        else:
            self.recording_path = output_path
        
        # Start recording
        self.current_device = sd.query_devices()
        self.current_recording = sd.rec(
            channels=ch,
            samplerate=sr,
            dtype='float32'
        )
        
        print(f"[AUDIO] Started recording for device: {device_id}")
        print(f"[AUDIO] Path: {self.recording_path}")
        print(f"[AUDIO] Format: {fmt}, SampleRate: {sr}, Channels: {ch}")
        
        return {
            "status": "started",
            "device_id": device_id,
            "format": fmt,
            "sample_rate": sr,
            "channels": ch,
            "path": self.recording_path
        }
    
    def stop(self, device_id: str) -> dict:
        """
        Stop recording audio
        
        Args:
            device_id: Device ID
            
        Returns:
            dict: Stopping status
        """
        if self.current_recording is not None:
            sd.wait()
            
            # Save recording
            fmt = self.default_format
            ext = "wav" if fmt == "wav" else "mp3" if fmt == "mp3" else "flac"
            if not self.recording_path:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                self.recording_path = f"/tmp/predator_audio_{device_id}_{timestamp}.{ext}"
            
            # Save to file
            try:
                sf.write(self.recording_path, self.current_recording, 
                        self.current_recording.samplerate)
                print(f"[AUDIO] Saved recording: {self.recording_path}")
            except Exception as e:
                print(f"[AUDIO] Error saving: {e}")
            
            # Reset
            self.current_recording = None
            self.recording_path = None
            
            return {
                "status": "stopped",
                "device_id": device_id,
                "path": self.recording_path
            }
        
        return {
            "status": "stopped",
            "device_id": device_id,
            "path": None
        }
