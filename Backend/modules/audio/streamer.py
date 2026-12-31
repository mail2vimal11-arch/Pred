# Predator System - Audio Streamer
# Version 1.0.0
# Streaming audio in real-time

import sounddevice as sd
import threading
from typing import Generator

class AudioStreamer:
    """Audio streamer for Predator System"""
    
    def __init__(self, default_format: str = "raw",
                 default_sample_rate: int = 44100,
                 default_channels: int = 1):
        self.default_format = default_format
        self.default_sample_rate = default_sample_rate
        self.default_channels = default_channels
        self.current_device = None
        self.stream = None
        self.running = False
        self.device_id = None
    
    def start(self, device_id: str, format: str = None,
              sample_rate: int = None, channels: int = None) -> dict:
        """
        Start streaming audio
        
        Args:
            device_id: Device ID
            format: Stream format
            sample_rate: Sample rate
            channels: Number of channels
            
        Returns:
            dict: Streaming status
        """
        # Set defaults
        fmt = format or self.default_format
        sr = sample_rate or self.default_sample_rate
        ch = channels or self.default_channels
        
        # Set device
        self.device_id = device_id
        self.current_device = sd.query_devices()
        
        print(f"[STREAMER] Started streaming for device: {device_id}")
        print(f"[STREAMER] Format: {fmt}, SampleRate: {sr}, Channels: {ch}")
        
        # Start stream
        self.stream = sd.Stream(
            channels=ch,
            samplerate=sr,
            dtype='float32',
            blocksize=1024,
            callback=self._stream_callback
        )
        self.stream.start()
        self.running = True
        
        return {
            "status": "streaming",
            "device_id": device_id,
            "format": fmt,
            "sample_rate": sr,
            "channels": ch
        }
    
    def stop(self, device_id: str) -> dict:
        """
        Stop streaming audio
        
        Args:
            device_id: Device ID
            
        Returns:
            dict: Stopping status
        """
        if self.stream is not None:
            self.running = False
            self.stream.stop()
            self.stream.wait()
            self.stream.close()
            self.stream = None
            
            print(f"[STREAMER] Stopped streaming for device: {device_id}")
        
        self.device_id = None
        return {
            "status": "stopped",
            "device_id": device_id
        }
    
    def _stream_callback(self, outdata, frames, time, status):
        """Stream callback"""
        if status:
            print(f"[STREAMER] Status: {status}")
