"""Tide Caller entry point.

Game loop: webcam capture -> pose detection -> state update -> scoring -> render -> audio.
Wires together state, scoring, renderer, audio, and progression modules.
Run with: python -m games.tide_caller.main
"""
