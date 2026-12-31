# Predator System - Audio Converter
# Version 1.0.0
# Converting between audio formats

import soundfile as sf
import sounddevice as sd
from typing import Optional
import uuid

class AudioConverter:
    """Audio converter for Predator System"""
    
    def __init__(self, default_sample_rate: int = 44100):
        self.default_sample_rate = default_sample_rate
    
    def convert(self, input_path: str, output_path: str,
                format: str, sample_rate: int = None) -> dict:
        """
        Convert audio format
        
        Args:
            input_path: Input file path
            output_path: Output file path
            format: Output format
            sample_rate: Target sample rate
            
        Returns:
            dict: Conversion status
        """
        # Read input file
        print(f"[CONVERTER] Reading: {input_path}")
        data, sr = sf.read(input_path)
        
        # Set defaults
        sr = sample_rate or self.default_sample_rate
        
        # Convert to output
        print(f"[CONVERTER] Converting to: {output_path}, format={format}, sr={sr}")
        sf.write(output_path, data, sr, format=format)
        
        print(f"[CONVERTER] Saved: {output_path}")
        
        return {
            "status": "converted",
            "input": input_path,
            "output": output_path,
            "format": format,
            "sample_rate": sr
        }
    
    def stream_to_file(self, device_id: str, output_path: str,
                       format: str = "wav", sample_rate: int = None,
                       duration: float = None) -> dict:
        """
        Stream audio to file
        
        Args:
            device_id: Device ID
            output_path: Output file path
            format: Output format
            sample_rate: Sample rate
            duration: Recording duration (optional)
            
        Returns:
            dict: Streaming status
        """
        from Backend.modules.audio import recorder, streamer
        
        # Start recorder
        recorder_result = recorder.start(
            device_id,
            output_path,
            format,
            sample_rate or self.default_sample_rate,
            1
        )
        
        # Stream
        streamer_result = streamer.stream_audio(
            device_id,
            "raw",
            sample_rate or self.default_sample_rate,
            1
        )
        
        # Wait for duration
        if duration:
            import time
            time.sleep(duration)
        
        # Stop
        recorder.stop(device_id)
        streamer.stop(device_id)
        
        return {
            "status": "streamed",
            "device_id": device_id,
            "output": output_path,
            "format": format
        }
