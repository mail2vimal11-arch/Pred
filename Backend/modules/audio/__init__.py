# Predator System - Audio Module
# Version 1.0.0
# Audio recording and streaming for surveillance

__version__ = "1.0.0"
__author__ = "Predator Systems Team"

# Core modules
from Backend.modules.audio.recorder import AudioRecorder
from Backend.modules.audio.streamer import AudioStreamer
from Backend.modules.audio.converter import AudioConverter

# Audio configuration
from Shared.constants import NETWORK_BUFFER_SIZE

# Audio recorder instance
audio_recorder = AudioRecorder()
audio_streamer = AudioStreamer()
audio_converter = AudioConverter()

# Audio functions
def start_recording(device_id: str, output_path: str = None, 
                    format: str = "wav", sample_rate: int = 44100,
                    channels: int = 1) -> dict:
    """
    Start audio recording
    
    Args:
        device_id: Device ID
        output_path: Output file path (optional, defaults to temp)
        format: Audio format (wav, mp3, flac)
        sample_rate: Sample rate in Hz
        channels: Number of channels
        
    Returns:
        dict: {"status": "started", "device_id": str, "format": str, "sample_rate": int}
    """
    return audio_recorder.start(device_id, output_path, format, sample_rate, channels)

def stop_recording(device_id: str) -> dict:
    """
    Stop audio recording
    
    Args:
        device_id: Device ID
        
    Returns:
        dict: {"status": "stopped", "device_id": str, "path": str}
    """
    return audio_recorder.stop(device_id)

def stream_audio(device_id: str, format: str = "raw", 
                 sample_rate: int = 44100, channels: int = 1) -> dict:
    """
    Start audio streaming
    
    Args:
        device_id: Device ID
        format: Stream format (raw, mp3)
        sample_rate: Sample rate in Hz
        channels: Number of channels
        
    Returns:
        dict: {"status": "streaming", "device_id": str, "format": str, "sample_rate": int}
    """
    return audio_streamer.start(device_id, format, sample_rate, channels)

def stop_streaming(device_id: str) -> dict:
    """
    Stop audio streaming
    
    Args:
        device_id: Device ID
        
    Returns:
        dict: {"status": "stopped", "device_id": str}
    """
    return audio_streamer.stop(device_id)

def convert_audio(input_path: str, output_path: str, 
                  format: str = "mp3", sample_rate: int = 44100) -> dict:
    """
    Convert audio format
    
    Args:
        input_path: Input file path
        output_path: Output file path
        format: Output format (wav, mp3, flac)
        sample_rate: Sample rate in Hz
        
    Returns:
        dict: {"status": "converted", "input": str, "output": str, "format": str}
    """
    return audio_converter.convert(input_path, output_path, format, sample_rate)
