#!/usr/bin/env python3
"""
Wake Word Training Tool

A simple GUI application for generating TTS training data and training
custom wake word detection models.
"""

import os
import sys
import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from pathlib import Path
import subprocess

# Configuration file path
CONFIG_FILE = Path(__file__).parent / "user_config.json"
DATA_DIR = Path(__file__).parent / "data"
OUTPUT_DIR = Path(__file__).parent / "output"


class WakeWordTrainerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Wake Word Trainer")
        self.root.geometry("700x850")
        self.root.resizable(True, True)

        # Load saved config
        self.config = self.load_config()

        # Create main container with padding
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky="nsew")

        # Configure grid weights for resizing
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        row = 0

        # === Wake Word Section ===
        ttk.Label(main_frame, text="Wake Word Configuration", font=("", 12, "bold")).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(0, 10)
        )
        row += 1

        ttk.Label(main_frame, text="Wake Word:").grid(row=row, column=0, sticky="w", pady=5)
        self.wake_word_var = tk.StringVar(value=self.config.get("wake_word", "Hey Assistant"))
        self.wake_word_entry = ttk.Entry(main_frame, textvariable=self.wake_word_var, width=40)
        self.wake_word_entry.grid(row=row, column=1, sticky="ew", pady=5, padx=(5, 0))
        row += 1

        ttk.Label(main_frame, text="Model Name:").grid(row=row, column=0, sticky="w", pady=5)
        self.model_name_var = tk.StringVar(value=self.config.get("model_name", "hey_assistant"))
        self.model_name_entry = ttk.Entry(main_frame, textvariable=self.model_name_var, width=40)
        self.model_name_entry.grid(row=row, column=1, sticky="ew", pady=5, padx=(5, 0))
        ttk.Label(main_frame, text="(lowercase, underscores)", foreground="gray").grid(
            row=row, column=2, sticky="w", padx=5
        )
        row += 1

        # Separator
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky="ew", pady=15
        )
        row += 1

        # === API Keys Section ===
        ttk.Label(main_frame, text="API Keys", font=("", 12, "bold")).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(0, 10)
        )
        row += 1

        ttk.Label(main_frame, text="OpenAI API Key:").grid(row=row, column=0, sticky="w", pady=5)
        self.openai_key_var = tk.StringVar(value=self.config.get("openai_api_key", ""))
        self.openai_key_entry = ttk.Entry(main_frame, textvariable=self.openai_key_var, width=40, show="*")
        self.openai_key_entry.grid(row=row, column=1, sticky="ew", pady=5, padx=(5, 0))
        self.show_openai_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(main_frame, text="Show", variable=self.show_openai_var,
                       command=lambda: self.toggle_show(self.openai_key_entry, self.show_openai_var)).grid(
            row=row, column=2, padx=5
        )
        row += 1

        ttk.Label(main_frame, text="ElevenLabs API Key:").grid(row=row, column=0, sticky="w", pady=5)
        self.elevenlabs_key_var = tk.StringVar(value=self.config.get("elevenlabs_api_key", ""))
        self.elevenlabs_key_entry = ttk.Entry(main_frame, textvariable=self.elevenlabs_key_var, width=40, show="*")
        self.elevenlabs_key_entry.grid(row=row, column=1, sticky="ew", pady=5, padx=(5, 0))
        self.show_elevenlabs_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(main_frame, text="Show", variable=self.show_elevenlabs_var,
                       command=lambda: self.toggle_show(self.elevenlabs_key_entry, self.show_elevenlabs_var)).grid(
            row=row, column=2, padx=5
        )
        row += 1

        ttk.Label(main_frame, text="MS Speech API Key:").grid(row=row, column=0, sticky="w", pady=5)
        self.ms_speech_key_var = tk.StringVar(value=self.config.get("ms_speech_api_key", ""))
        self.ms_speech_key_entry = ttk.Entry(main_frame, textvariable=self.ms_speech_key_var, width=40, show="*")
        self.ms_speech_key_entry.grid(row=row, column=1, sticky="ew", pady=5, padx=(5, 0))
        self.show_ms_speech_key_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(main_frame, text="Show", variable=self.show_ms_speech_key_var,
                       command=lambda: self.toggle_show(self.ms_speech_key_entry, self.show_ms_speech_key_var)).grid(
            row=row, column=2, padx=5
        )
        row += 1

        ttk.Label(main_frame, text="MS Speech API Region:").grid(row=row, column=0, sticky="w", pady=5)
        self.ms_speech_region_var = tk.StringVar(value=self.config.get("ms_speech_api_region", ""))
        self.ms_speech_region_entry = ttk.Entry(main_frame, textvariable=self.ms_speech_region_var, width=40, show="*")
        self.ms_speech_region_entry.grid(row=row, column=1, sticky="ew", pady=5, padx=(5, 0))
        self.show_ms_speech_region_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(main_frame, text="Show", variable=self.show_ms_speech_region_var,
                       command=lambda: self.toggle_show(self.ms_speech_region_entry, self.show_ms_speech_region_var)).grid(
            row=row, column=2, padx=5
        )
        row += 1

        # Separator
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky="ew", pady=15
        )
        row += 1

        # === TTS Generation Section ===
        ttk.Label(main_frame, text="Generate Training Audio", font=("", 12, "bold")).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(0, 10)
        )
        row += 1

        # OpenAI options
        self.use_openai_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(main_frame, text="Use OpenAI TTS", variable=self.use_openai_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=2
        )
        row += 1

        ttk.Label(main_frame, text="  Voices:").grid(row=row, column=0, sticky="w")
        self.openai_voices_var = tk.StringVar(value="alloy, echo, fable, nova, onyx, shimmer")
        ttk.Entry(main_frame, textvariable=self.openai_voices_var, width=40).grid(
            row=row, column=1, sticky="ew", padx=(5, 0)
        )
        row += 1

        ttk.Label(main_frame, text="  Speed variations:").grid(row=row, column=0, sticky="w")
        self.openai_speeds_var = tk.StringVar(value="0.9, 0.95, 1.0, 1.05, 1.1")
        ttk.Entry(main_frame, textvariable=self.openai_speeds_var, width=40).grid(
            row=row, column=1, sticky="ew", padx=(5, 0)
        )
        row += 1

        # ElevenLabs options
        self.use_elevenlabs_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(main_frame, text="Use ElevenLabs TTS", variable=self.use_elevenlabs_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(10, 2)
        )
        row += 1

        ttk.Label(main_frame, text="  Voice count:").grid(row=row, column=0, sticky="w")
        self.elevenlabs_count_var = tk.StringVar(value="10")
        ttk.Entry(main_frame, textvariable=self.elevenlabs_count_var, width=10).grid(
            row=row, column=1, sticky="w", padx=(5, 0)
        )
        ttk.Label(main_frame, text="(uses random voices from library)", foreground="gray").grid(
            row=row, column=2, sticky="w", padx=5
        )
        row += 1

        # Microsoft Speech options
        self.use_ms_speech_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(main_frame, text="Use Microsoft TTS", variable=self.use_ms_speech_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=2
        )
        row += 1

        ttk.Label(main_frame, text="  Voices:").grid(row=row, column=0, sticky="w")
        self.ms_speech_voices_var = tk.StringVar(value="en-US-TonyNeural, en-US-GuyNeural, en-US-EmmaNeural, en-US-JasonNeural, en-US-CoraNeural, en-US-DavisNeural")
        ttk.Entry(main_frame, textvariable=self.ms_speech_voices_var, width=40).grid(
            row=row, column=1, sticky="ew", padx=(5, 0)
        )
        row += 1

        ttk.Label(main_frame, text="  Speed variations:").grid(row=row, column=0, sticky="w")
        self.ms_speech_speeds_var = tk.StringVar(value="0.7, 0.8, 0.9, 1.0, 1.1")
        ttk.Entry(main_frame, textvariable=self.ms_speech_speeds_var, width=40).grid(
            row=row, column=1, sticky="ew", padx=(5, 0)
        )
        row += 1

        # Generate button
        self.generate_btn = ttk.Button(main_frame, text="Generate Positive Audio (Wake Word)", command=self.generate_audio)
        self.generate_btn.grid(row=row, column=0, columnspan=3, pady=10)
        row += 1

        # Separator
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky="ew", pady=10
        )
        row += 1

        # === Negative Samples Section ===
        ttk.Label(main_frame, text="Generate Negative Samples", font=("", 12, "bold")).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(0, 10)
        )
        row += 1

        ttk.Label(main_frame, text="Negative samples help reduce false positives:", foreground="gray").grid(
            row=row, column=0, columnspan=3, sticky="w"
        )
        row += 1

        # Negative sample options
        neg_frame = ttk.Frame(main_frame)
        neg_frame.grid(row=row, column=0, columnspan=3, sticky="w", pady=5)

        self.gen_confusables_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(neg_frame, text="Confusable words (similar-sounding)",
                       variable=self.gen_confusables_var).pack(side="left", padx=(0, 15))

        self.gen_common_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(neg_frame, text="Common phrases",
                       variable=self.gen_common_var).pack(side="left", padx=(0, 15))

        self.gen_silence_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(neg_frame, text="Silence/noise",
                       variable=self.gen_silence_var).pack(side="left")
        row += 1

        self.gen_negatives_btn = ttk.Button(main_frame, text="Generate Negative Samples",
                                           command=self.generate_negatives)
        self.gen_negatives_btn.grid(row=row, column=0, columnspan=3, pady=10)
        row += 1

        # Separator
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky="ew", pady=10
        )
        row += 1

        # === Training Section ===
        ttk.Label(main_frame, text="Train Model", font=("", 12, "bold")).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(0, 10)
        )
        row += 1

        # Training type selection
        ttk.Label(main_frame, text="Training type:").grid(row=row, column=0, sticky="w", pady=5)
        self.training_type_var = tk.StringVar(value="openwakeword")
        training_frame = ttk.Frame(main_frame)
        training_frame.grid(row=row, column=1, columnspan=2, sticky="w", padx=(5, 0))
        ttk.Radiobutton(training_frame, text="OpenWakeWord (recommended)",
                       variable=self.training_type_var, value="openwakeword").pack(side="left")
        ttk.Radiobutton(training_frame, text="Simple CNN",
                       variable=self.training_type_var, value="simple").pack(side="left", padx=(20, 0))
        row += 1

        # Augmentation option
        self.augment_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(main_frame, text="Apply data augmentation (noise, reverb, speed, volume)",
                       variable=self.augment_var).grid(row=row, column=0, columnspan=3, sticky="w", pady=5)
        row += 1

        # Train button
        self.train_btn = ttk.Button(main_frame, text="Train Model", command=self.train_model)
        self.train_btn.grid(row=row, column=0, columnspan=3, pady=15)
        row += 1

        # Separator
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky="ew", pady=15
        )
        row += 1

        # === Export Section ===
        ttk.Label(main_frame, text="Export Model", font=("", 12, "bold")).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(0, 10)
        )
        row += 1

        ttk.Label(main_frame, text="Export the trained model to ONNX format for deployment.", foreground="gray").grid(
            row=row, column=0, columnspan=3, sticky="w"
        )
        row += 1

        # Export button
        self.export_btn = ttk.Button(main_frame, text="Export to ONNX", command=self.export_model)
        self.export_btn.grid(row=row, column=0, columnspan=3, pady=15)
        row += 1

        # Separator
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky="ew", pady=15
        )
        row += 1

        # === Log Section ===
        ttk.Label(main_frame, text="Log", font=("", 12, "bold")).grid(
            row=row, column=0, columnspan=3, sticky="w", pady=(0, 5)
        )
        row += 1

        self.log_text = scrolledtext.ScrolledText(main_frame, height=12, width=80, state="disabled")
        self.log_text.grid(row=row, column=0, columnspan=3, sticky="nsew", pady=5)
        main_frame.rowconfigure(row, weight=1)
        row += 1

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(10, 0))

        # Save config on close
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Log startup
        self.log("Wake Word Trainer started")
        self.log(f"Python: {sys.executable} ({sys.version.split()[0]})")
        self.log(f"Data directory: {DATA_DIR}")
        self.log(f"Output directory: {OUTPUT_DIR}")

        # Check for required packages
        self._check_packages()

    def toggle_show(self, entry, var):
        entry.config(show="" if var.get() else "*")

    def _check_packages(self):
        """Check and report package availability at startup."""
        packages = {
            "openai": "TTS generation",
            "elevenlabs": "TTS generation",
            "pydub": "MP3 to WAV conversion",
            "torch": "Model training",
            "torchaudio": "Audio processing",
        }
        missing = []
        for pkg, purpose in packages.items():
            try:
                __import__(pkg)
                self.log(f"  {pkg}: OK")
            except ImportError:
                self.log(f"  {pkg}: NOT FOUND ({purpose})")
                missing.append(pkg)

        if missing:
            self.log(f"\nTo install missing packages: pip install {' '.join(missing)}")

    def load_config(self):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r") as f:
                    return json.load(f)
            except:
                pass
        return {}

    def save_config(self):
        config = {
            "wake_word": self.wake_word_var.get(),
            "model_name": self.model_name_var.get(),
            "openai_api_key": self.openai_key_var.get(),
            "elevenlabs_api_key": self.elevenlabs_key_var.get(),
            "ms_speech_api_key": self.ms_speech_key_var.get(),
            "ms_speech_api_region": self.ms_speech_region_var.get(),
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=2)

    def on_close(self):
        self.save_config()
        self.root.destroy()

    def log(self, message):
        self.log_text.config(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")
        self.root.update_idletasks()

    def set_status(self, message):
        self.status_var.set(message)
        self.root.update_idletasks()

    def update_config_py(self):
        """Update config.py with current settings."""
        wake_word = self.wake_word_var.get()
        model_name = self.model_name_var.get()

        config_path = Path(__file__).parent / "config.py"

        # Read current config
        with open(config_path, "r") as f:
            content = f.read()

        # Update WAKE_WORD and MODEL_NAME
        import re
        content = re.sub(r'WAKE_WORD = ".*?"', f'WAKE_WORD = "{wake_word}"', content)
        content = re.sub(r'MODEL_NAME = ".*?"', f'MODEL_NAME = "{model_name}"', content)

        with open(config_path, "w") as f:
            f.write(content)

    def generate_audio(self):
        """Generate TTS audio files."""
        wake_word = self.wake_word_var.get().strip()
        if not wake_word:
            messagebox.showerror("Error", "Please enter a wake word")
            return

        use_openai = self.use_openai_var.get()
        use_elevenlabs = self.use_elevenlabs_var.get()
        use_ms_speech = self.use_ms_speech_var.get()

        if use_openai and not self.openai_key_var.get().strip():
            messagebox.showerror("Error", "Please enter OpenAI API key")
            return

        if use_elevenlabs and not self.elevenlabs_key_var.get().strip():
            messagebox.showerror("Error", "Please enter ElevenLabs API key")
            return

        if use_ms_speech and not self.ms_speech_key_var.get().strip():
            messagebox.showerror("Error", "Please enter Microsoft Speech API key")
            return

        if use_ms_speech and not self.ms_speech_region_var.get().strip():
            messagebox.showerror("Error", "Please enter Microsoft Speech API region")
            return

        if not use_openai and not use_elevenlabs and not use_ms_speech:
            messagebox.showerror("Error", "Please select at least one TTS provider")
            return

        # Disable button during generation
        self.generate_btn.config(state="disabled")
        self.set_status("Generating audio...")

        # Run in background thread
        thread = threading.Thread(target=self._generate_audio_thread)
        thread.daemon = True
        thread.start()

    def _ms_speech_generator(self, text, voice, speed, filepath):
        try:
            import soundfile as sf
            import azure.cognitiveservices.speech as msSpeech
            import numpy as np

            ssml = (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="en-US">'
                        f'<voice name="{voice}">'
                            f'<mstts:express-as style="chat">'
                                f'<prosody rate="{speed}">'
                                    f'{text}'
                                f'</prosody>'
                            f'</mstts:express-as>'
                        f'</voice>'
                    f'</speak>')

            sample_rate = 44100  
            speech_config = msSpeech.SpeechConfig(subscription=self.ms_speech_key_var.get().strip(),
                                                    region=self.ms_speech_region_var.get().strip())
            speech_config.set_speech_synthesis_output_format(msSpeech.SpeechSynthesisOutputFormat.Raw44100Hz16BitMonoPcm)
            speech_config.speech_synthesis_voice_name = voice

            speech_synthesizer = msSpeech.SpeechSynthesizer(speech_config=speech_config)

            result = speech_synthesizer.speak_ssml_async(ssml).get()

            if result.reason == msSpeech.ResultReason.SynthesizingAudioCompleted:
                audio_data = result.audio_data
                audio_data = np.frombuffer(result.audio_data, dtype=np.int16)
                sf.write(filepath, audio_data, sample_rate)
            elif result.reason == msSpeech.ResultReason.Canceled:
                cancellation_details = result.cancellation_details
                error_msg = cancellation_details.error_details if cancellation_details.reason == msSpeech.CancellationReason.Error else None
                self.log(f'MS Speech TTS canceled: {cancellation_details.reason}, error: {error_msg}')
                return False

        except Exception as e:
            self.log(f"  Error: {e}")
            return False

        return True

    def _generate_audio_thread(self):
        try:
            wake_word = self.wake_word_var.get().strip()
            positive_dir = DATA_DIR / "positive"
            positive_dir.mkdir(parents=True, exist_ok=True)

            total_files = 0

            # Generate OpenAI TTS
            if self.use_openai_var.get():
                self.log("\n=== Generating OpenAI TTS ===")
                try:
                    from openai import OpenAI
                    client = OpenAI(api_key=self.openai_key_var.get().strip())

                    voices = [v.strip() for v in self.openai_voices_var.get().split(",")]
                    speeds = [float(s.strip()) for s in self.openai_speeds_var.get().split(",")]

                    for voice in voices:
                        for speed in speeds:
                            try:
                                self.log(f"Generating: {voice} @ {speed}x...")
                                response = client.audio.speech.create(
                                    model="tts-1-hd",
                                    voice=voice,
                                    input=wake_word,
                                    speed=speed
                                )

                                filename = f"openai_{voice}_{speed:.2f}.mp3"
                                filepath = positive_dir / filename
                                response.stream_to_file(str(filepath))
                                total_files += 1

                            except Exception as e:
                                self.log(f"  Error: {e}")

                    self.log(f"OpenAI: Generated {total_files} files")

                except ImportError:
                    self.log("Error: openai package not installed. Run: pip install openai")
                except Exception as e:
                    self.log(f"OpenAI error: {e}")

            # Generate ElevenLabs TTS
            if self.use_elevenlabs_var.get():
                self.log("\n=== Generating ElevenLabs TTS ===")
                try:
                    from elevenlabs.client import ElevenLabs

                    client = ElevenLabs(api_key=self.elevenlabs_key_var.get().strip())

                    # Get available voices
                    voices_response = client.voices.get_all()
                    voices = voices_response.voices

                    count = int(self.elevenlabs_count_var.get())
                    count = min(count, len(voices))

                    self.log(f"Found {len(voices)} voices, using {count}")

                    elevenlabs_count = 0
                    for i, voice in enumerate(voices[:count]):
                        try:
                            self.log(f"Generating: {voice.name}...")

                            # Use the new API method
                            audio_generator = client.text_to_speech.convert(
                                text=wake_word,
                                voice_id=voice.voice_id,
                                model_id="eleven_multilingual_v2"
                            )

                            filename = f"elevenlabs_{voice.voice_id[:8]}.mp3"
                            filepath = positive_dir / filename

                            with open(filepath, "wb") as f:
                                for chunk in audio_generator:
                                    f.write(chunk)

                            elevenlabs_count += 1
                            total_files += 1

                        except Exception as e:
                            self.log(f"  Error: {e}")

                    self.log(f"ElevenLabs: Generated {elevenlabs_count} files")

                except ImportError:
                    self.log("Error: elevenlabs package not installed. Run: pip install elevenlabs")
                except Exception as e:
                    self.log(f"ElevenLabs error: {e}")

            # Generate Microsoft Speech TTS
            if self.use_ms_speech_var.get():
                self.log("\n=== Generating Microsoft Speech TTS ===")

                voices = [v.strip() for v in self.ms_speech_voices_var.get().split(",")]
                speeds = [float(s.strip()) for s in self.ms_speech_speeds_var.get().split(",")]

                for voice in voices:
                    for speed in speeds:
                        filename = f"ms_speech_{voice}_{speed:.2f}.mp3"
                        filepath = positive_dir / filename

                        if os.path.exists(filepath):
                            self.log("\nSkipping existing file")
                            continue

                        if self._ms_speech_generator(wake_word, voice, speed, filepath):
                            total_files += 1

                self.log(f"Microsoft TTS: Generated {total_files} files")

            # Convert MP3 to WAV
            self.log("\n=== Converting to WAV ===")
            self._convert_mp3_to_wav(positive_dir)

            self.log(f"\nDone! Generated {total_files} audio files")
            self.log(f"Files saved to: {positive_dir}")

            self.root.after(0, lambda: self.set_status(f"Generated {total_files} files"))
            self.root.after(0, lambda: messagebox.showinfo("Success", f"Generated {total_files} audio files"))

        except Exception as e:
            self.log(f"Error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.root.after(0, lambda: self.generate_btn.config(state="normal"))

    def _convert_mp3_to_wav(self, directory):
        """Convert MP3 files to WAV format."""
        mp3_files = list(directory.glob("*.mp3"))
        if not mp3_files:
            self.log("No MP3 files to convert")
            return

        converted = 0

        # Try pydub first (requires ffmpeg)
        try:
            from pydub import AudioSegment

            for mp3_path in mp3_files:
                try:
                    wav_path = mp3_path.with_suffix(".wav")

                    # Load MP3 and convert
                    audio = AudioSegment.from_mp3(str(mp3_path))

                    # Convert to mono 16kHz
                    audio = audio.set_channels(1).set_frame_rate(16000)

                    # Export as WAV
                    audio.export(str(wav_path), format="wav")

                    # Remove original MP3
                    mp3_path.unlink()
                    converted += 1
                    self.log(f"Converted: {mp3_path.name} -> {wav_path.name}")

                except Exception as e:
                    self.log(f"  Error converting {mp3_path.name}: {e}")

            if converted > 0:
                self.log(f"Converted {converted} files using pydub")
                return

        except ImportError:
            self.log("pydub not available, trying alternative...")
        except Exception as e:
            self.log(f"pydub failed: {e}, trying alternative...")

        # Fallback: try soundfile + audioread
        try:
            import soundfile as sf
            import numpy as np

            for mp3_path in mp3_files:
                try:
                    wav_path = mp3_path.with_suffix(".wav")

                    # Use audioread as backend
                    import audioread
                    with audioread.audio_open(str(mp3_path)) as f:
                        sr = f.samplerate
                        channels = f.channels
                        data = []
                        for block in f:
                            data.append(np.frombuffer(block, dtype=np.int16))
                        audio = np.concatenate(data)

                    # Convert to float
                    audio = audio.astype(np.float32) / 32768.0

                    # Convert to mono if stereo
                    if channels > 1:
                        audio = audio.reshape(-1, channels).mean(axis=1)

                    # Resample to 16kHz if needed
                    if sr != 16000:
                        from scipy import signal
                        num_samples = int(len(audio) * 16000 / sr)
                        audio = signal.resample(audio, num_samples)

                    # Save as WAV
                    sf.write(str(wav_path), audio, 16000)
                    mp3_path.unlink()
                    converted += 1
                    self.log(f"Converted: {mp3_path.name} -> {wav_path.name}")

                except Exception as e:
                    self.log(f"  Error converting {mp3_path.name}: {e}")

            if converted > 0:
                self.log(f"Converted {converted} files using soundfile")
                return

        except ImportError:
            pass

        # If all else fails, keep MP3 files - training script can try to load them
        if converted == 0:
            self.log("WARNING: Could not convert MP3 to WAV")
            self.log("Install ffmpeg for pydub: https://ffmpeg.org/download.html")
            self.log("Or run: pip install audioread")
            self.log("MP3 files kept - training may still work with librosa")

    def generate_negatives(self):
        """Generate negative training samples."""
        wake_word = self.wake_word_var.get().strip()
        if not wake_word:
            messagebox.showerror("Error", "Please enter a wake word")
            return

        openai_key = self.openai_key_var.get().strip()
        ms_speech_key = self.ms_speech_key_var.get().strip()
        if (not openai_key and not ms_speech_key) and (self.gen_confusables_var.get() or self.gen_common_var.get()):
            messagebox.showerror("Error", "OpenAI API key required for TTS generation")
            return

        if not self.gen_confusables_var.get() and not self.gen_common_var.get() and not self.gen_silence_var.get():
            messagebox.showerror("Error", "Please select at least one type of negative sample")
            return

        self.gen_negatives_btn.config(state="disabled")
        self.set_status("Generating negative samples...")

        thread = threading.Thread(target=self._generate_negatives_thread)
        thread.daemon = True
        thread.start()

    def _generate_negatives_thread(self):
        """Background thread for negative sample generation."""
        try:
            wake_word = self.wake_word_var.get().strip()
            openai_key = self.openai_key_var.get().strip()
            total_generated = 0

            # Import the generator functions
            try:
                from augmentation import generate_confusable_words, get_common_phrases
            except ImportError:
                self.log("Warning: augmentation module not found, using fallback")
                generate_confusable_words = lambda w: ["hey there", "hey you", "okay"]
                get_common_phrases = lambda: ["hello", "thank you", "what time is it"]

            # Generate confusable samples
            if self.gen_confusables_var.get():
                self.log("\n=== Generating Confusable Samples ===")
                confusables = generate_confusable_words(wake_word)
                self.log(f"Found {len(confusables)} confusable words/phrases")

                confusable_dir = DATA_DIR / "confusable"
                confusable_dir.mkdir(parents=True, exist_ok=True)

                if self.use_openai_var.get():
                    try:
                        from openai import OpenAI
                        client = OpenAI(api_key=openai_key)

                        voices = ["alloy", "echo", "fable", "nova", "onyx", "shimmer"]
                        for i, text in enumerate(confusables[:30]):  # Limit to 30
                            voice = voices[i % len(voices)]
                            self.log(f"  Generating: '{text}' ({voice})")

                            try:
                                response = client.audio.speech.create(
                                    model="tts-1-hd",
                                    voice=voice,
                                    input=text,
                                    speed=1.0
                                )
                                safe_name = "".join(c if c.isalnum() else "_" for c in text)[:30]
                                filepath = confusable_dir / f"confusable_{safe_name}_{voice}.mp3"
                                response.stream_to_file(str(filepath))
                                total_generated += 1
                            except Exception as e:
                                self.log(f"    Error: {e}")

                        self.log(f"Generated {total_generated} confusable samples")

                    except ImportError:
                        self.log("Error: openai package not installed")

                if self.use_ms_speech_var.get():
                    voices = [v.strip() for v in self.ms_speech_voices_var.get().split(",")]

                    for i, text in enumerate(confusables[:30]):  # Limit to 30
                        for voice in voices:
                            self.log(f"  Generating: '{text}' ({voice})")

                            safe_name = "".join(c if c.isalnum() else "_" for c in text)[:30]
                            filepath = confusable_dir / f"confusable_{safe_name}_{voice}.mp3"

                            if os.path.exists(filepath):
                                self.log("\nSkipping existing file")
                                continue

                            if self._ms_speech_generator(text, voice, 1.0, filepath):
                                total_generated += 1

                    self.log(f"Generated {total_generated} confusable samples")

            # Generate common phrase samples
            if self.gen_common_var.get():
                self.log("\n=== Generating Common Phrase Samples ===")
                phrases = get_common_phrases()
                self.log(f"Generating {len(phrases)} common phrases")

                negative_dir = DATA_DIR / "negative"
                negative_dir.mkdir(parents=True, exist_ok=True)

                neg_count = 0

                if self.use_openai_var.get():
                    try:
                        from openai import OpenAI
                        client = OpenAI(api_key=openai_key)

                        voices = ["alloy", "echo", "fable", "nova", "onyx", "shimmer"]
                        neg_count = 0
                        for i, text in enumerate(phrases):
                            voice = voices[i % len(voices)]
                            self.log(f"  Generating: '{text}' ({voice})")

                            try:
                                response = client.audio.speech.create(
                                    model="tts-1-hd",
                                    voice=voice,
                                    input=text,
                                    speed=1.0
                                )
                                safe_name = "".join(c if c.isalnum() else "_" for c in text)[:30]
                                filepath = negative_dir / f"negative_{safe_name}_{voice}.mp3"
                                response.stream_to_file(str(filepath))
                                neg_count += 1
                                total_generated += 1
                            except Exception as e:
                                self.log(f"    Error: {e}")

                        self.log(f"Generated {neg_count} common phrase samples")

                    except ImportError:
                        self.log("Error: openai package not installed")

                if self.use_ms_speech_var.get():
                    voices = [v.strip() for v in self.ms_speech_voices_var.get().split(",")]

                    for i, text in enumerate(phrases):
                        for voice in voices:
                            self.log(f"  Generating: '{text}' ({voice})")

                            safe_name = "".join(c if c.isalnum() else "_" for c in text)[:30]
                            filepath = negative_dir / f"negative_{safe_name}_{voice}.mp3"

                            if os.path.exists(filepath):
                                self.log("\nSkipping existing file")
                                continue

                            if self._ms_speech_generator(text, voice, 1.0, filepath):
                                neg_count += 1
                                total_generated += 1

            # Generate silence samples
            if self.gen_silence_var.get():
                self.log("\n=== Generating Silence/Noise Samples ===")
                try:
                    import numpy as np
                    from scipy.io import wavfile

                    negative_dir = DATA_DIR / "negative"
                    negative_dir.mkdir(parents=True, exist_ok=True)

                    silence_count = 10
                    for i in range(silence_count):
                        samples = 16000 * 2  # 2 seconds at 16kHz
                        noise_level = 0.001 * (i + 1) / silence_count
                        # Generate noise and convert to int16
                        audio = (np.random.randn(samples) * noise_level * 32767).astype(np.int16)

                        filepath = negative_dir / f"silence_{i:03d}.wav"
                        wavfile.write(str(filepath), 16000, audio)
                        total_generated += 1

                    self.log(f"Generated {silence_count} silence samples")

                except ImportError as e:
                    self.log(f"Error generating silence: {e}")

            # Convert MP3 to WAV
            self.log("\n=== Converting to WAV ===")
            self._convert_all_mp3_to_wav()

            self.log(f"\nDone! Generated {total_generated} total negative samples")
            self.root.after(0, lambda: self.set_status(f"Generated {total_generated} negative samples"))
            self.root.after(0, lambda: messagebox.showinfo("Success",
                f"Generated {total_generated} negative samples!\n\n"
                f"Confusables: data/confusable/\n"
                f"Negatives: data/negative/"))

        except Exception as e:
            self.log(f"Error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.root.after(0, lambda: self.gen_negatives_btn.config(state="normal"))

    def _convert_all_mp3_to_wav(self):
        """Convert all MP3 files in data directories to WAV."""
        try:
            from pydub import AudioSegment

            converted = 0
            for subdir in ["positive", "negative", "confusable"]:
                directory = DATA_DIR / subdir
                if not directory.exists():
                    continue

                mp3_files = list(directory.glob("*.mp3"))
                for mp3_path in mp3_files:
                    try:
                        wav_path = mp3_path.with_suffix(".wav")
                        if wav_path.exists():
                            mp3_path.unlink()
                            continue

                        audio = AudioSegment.from_mp3(str(mp3_path))
                        audio = audio.set_channels(1).set_frame_rate(16000)
                        audio.export(str(wav_path), format="wav")
                        mp3_path.unlink()
                        converted += 1
                        self.log(f"  Converted: {mp3_path.name}")
                    except Exception as e:
                        self.log(f"  Error converting {mp3_path.name}: {e}")

            self.log(f"Converted {converted} MP3 files to WAV")

        except ImportError:
            self.log("Warning: pydub not installed. Run: pip install pydub")

    def train_model(self):
        """Train the wake word model."""
        wake_word = self.wake_word_var.get().strip()
        model_name = self.model_name_var.get().strip()

        if not wake_word:
            messagebox.showerror("Error", "Please enter a wake word")
            return

        if not model_name:
            messagebox.showerror("Error", "Please enter a model name")
            return

        # Check for training data
        positive_dir = DATA_DIR / "positive"
        wav_files = list(positive_dir.glob("*.wav"))

        if len(wav_files) == 0:
            messagebox.showerror("Error", f"No WAV files found in {positive_dir}\nPlease generate audio first.")
            return

        # Update config.py
        self.update_config_py()

        # Disable button during training
        self.train_btn.config(state="disabled")
        self.set_status("Training model...")

        # Run in background thread
        thread = threading.Thread(target=self._train_model_thread)
        thread.daemon = True
        thread.start()

    def _train_model_thread(self):
        try:
            training_type = self.training_type_var.get()

            if training_type == "openwakeword":
                script = "train_openwakeword.py"
            else:
                script = "train_simple.py"

            script_path = Path(__file__).parent / script

            self.log(f"\n=== Training with {script} ===")
            self.log(f"Wake word: {self.wake_word_var.get()}")
            self.log(f"Model name: {self.model_name_var.get()}")

            # Apply augmentation if selected
            if self.augment_var.get():
                self.log("\nApplying data augmentation...")
                self._augment_data()

            # Run training script
            self.log("\nStarting training...\n")

            process = subprocess.Popen(
                [sys.executable, str(script_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                cwd=str(Path(__file__).parent)
            )

            for line in iter(process.stdout.readline, ''):
                self.log(line.rstrip())

            process.wait()

            if process.returncode == 0:
                self.log("\nTraining complete!")
                output_dir = OUTPUT_DIR
                self.log(f"Model saved to: {output_dir}")
                self.root.after(0, lambda: self.set_status("Training complete"))
                self.root.after(0, lambda: messagebox.showinfo("Success", f"Model trained successfully!\nSaved to: {output_dir}"))
            else:
                self.log(f"\nTraining failed with code {process.returncode}")
                self.root.after(0, lambda: self.set_status("Training failed"))
                self.root.after(0, lambda: messagebox.showerror("Error", "Training failed. Check the log for details."))

        except Exception as e:
            self.log(f"Error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.root.after(0, lambda: self.train_btn.config(state="normal"))

    def _augment_data(self):
        """Apply data augmentation to training files."""
        try:
            import soundfile as sf
            import numpy as np
            import random

            positive_dir = DATA_DIR / "positive"
            wav_files = list(positive_dir.glob("*.wav"))

            augmented_count = 0

            for wav_path in wav_files:
                # Skip already augmented files
                if "_aug_" in wav_path.name:
                    continue

                try:
                    audio, sr = sf.read(str(wav_path), dtype='float32')
                    base_name = wav_path.stem

                    # Noise augmentation
                    noise_level = random.uniform(0.002, 0.01)
                    noisy = audio + np.random.randn(*audio.shape).astype(np.float32) * noise_level
                    noisy_path = positive_dir / f"{base_name}_aug_noise.wav"
                    sf.write(str(noisy_path), noisy, sr)
                    augmented_count += 1

                    # Volume augmentation
                    gain = random.uniform(0.7, 1.3)
                    vol_adjusted = audio * gain
                    vol_path = positive_dir / f"{base_name}_aug_vol.wav"
                    sf.write(str(vol_path), vol_adjusted, sr)
                    augmented_count += 1

                except Exception as e:
                    self.log(f"  Augmentation error for {wav_path.name}: {e}")

            self.log(f"Created {augmented_count} augmented samples")

        except ImportError:
            self.log("Warning: soundfile not installed, skipping augmentation")

    def export_model(self):
        """Export the trained model to ONNX format."""
        model_name = self.model_name_var.get().strip()

        if not model_name:
            messagebox.showerror("Error", "Please enter a model name")
            return

        # Check for trained model
        pt_file = OUTPUT_DIR / f"{model_name}.pt"
        if not pt_file.exists():
            messagebox.showerror("Error", f"No trained model found: {pt_file}\nPlease train the model first.")
            return

        # Update config.py
        self.update_config_py()

        # Disable button during export
        self.export_btn.config(state="disabled")
        self.set_status("Exporting model...")

        # Run in background thread
        thread = threading.Thread(target=self._export_model_thread)
        thread.daemon = True
        thread.start()

    def _export_model_thread(self):
        try:
            model_name = self.model_name_var.get().strip()

            self.log(f"\n=== Exporting Model to ONNX ===")
            self.log(f"Model name: {model_name}")

            # Run export script
            script_path = Path(__file__).parent / "export_onnx.py"

            process = subprocess.Popen(
                [sys.executable, str(script_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                cwd=str(Path(__file__).parent)
            )

            for line in iter(process.stdout.readline, ''):
                self.log(line.rstrip())

            process.wait()

            if process.returncode == 0:
                onnx_path = OUTPUT_DIR / f"{model_name}.onnx"
                self.log(f"\nExport complete!")
                self.log(f"ONNX model: {onnx_path}")

                if onnx_path.exists():
                    size_kb = onnx_path.stat().st_size / 1024
                    self.log(f"Size: {size_kb:.1f} KB")

                self.root.after(0, lambda: self.set_status("Export complete"))
                self.root.after(0, lambda: messagebox.showinfo("Success", f"Model exported successfully!\n\n{onnx_path}"))
            else:
                self.log(f"\nExport failed with code {process.returncode}")
                self.root.after(0, lambda: self.set_status("Export failed"))
                self.root.after(0, lambda: messagebox.showerror("Error", "Export failed. Check the log for details."))

        except Exception as e:
            self.log(f"Error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.root.after(0, lambda: self.export_btn.config(state="normal"))


def main():
    # Ensure directories exist
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "positive").mkdir(exist_ok=True)
    (DATA_DIR / "negative").mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    root = tk.Tk()
    app = WakeWordTrainerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
