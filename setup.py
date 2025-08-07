#!/usr/bin/env python3
"""
Setup script for Chameleon Discord Bot
Alternative to pyproject.toml for deployment platforms that prefer setup.py
"""

from setuptools import setup, find_packages
import os

# Read README for long description
long_description = "Discord bot hosting 'The Chameleon' multiplayer social deduction game"
if os.path.exists("replit.md"):
    with open("replit.md", "r", encoding="utf-8") as f:
        long_description = f.read()

setup(
    name="chameleon-discord-bot",
    version="0.1.0",
    description="Discord bot hosting 'The Chameleon' multiplayer social deduction game",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Replit User",
    python_requires=">=3.11",
    install_requires=[
        "discord.py>=2.5.2",
    ],
    py_modules=["main", "bot", "config", "database"],
    packages=find_packages(include=["cogs", "cogs.*"]),
    package_data={
        "": ["data/*.json", "game_data/*.json", "*.md", "*.txt"],
    },
    include_package_data=True,
    entry_points={
        "console_scripts": [
            "chameleon-bot=main:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
    ],
    zip_safe=False,
)