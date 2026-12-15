"""ANSI terminal color utilities for formatting simulation output."""

import sys


class Color:
    """Manages ANSI escape codes and text colorization for terminal output.

    Attributes:
        RESET: ANSI sequence to reset terminal formatting to default.
        ERR_COLOR: ANSI sequence for bold red error messages.
        COLOR_MAP: Mapping of color names to their corresponding ANSI
            escape codes.
    """
    RESET = "\033[0m"
    ERR_COLOR = "\033[1;38;5;1m"

    COLOR_MAP: dict[str, str] = {
        'red': "\033[1;38;5;9m",
        'cyan': "\033[1;38;5;51m",
        'blue': "\033[1;38;5;21m",
        'green': "\033[1;38;5;2m",
        'yellow': "\033[1;38;5;11m",
        'orange': "\033[1;38;5;214m",
        'purple': "\033[1;38;5;5m",
        'magenta': "\033[1;38;5;201m",
        'brown': "\033[1;33m",
        'maroon': "\033[1;38;5;1m",
        'darkred': "\033[1;38;5;88m",
        'crimson': "\033[1;38;2;220;20;60m",
        'violet': "\033[1;38;5;177m",
        'lime': "\033[1;38;5;10m",
        'gold': "\033[1;38;5;220m",
        'default': "\033[0m"
    }

    def should_use_colors(self) -> bool:
        """Determines whether ANSI colors should be enabled for stdout.

        Returns:
            True if standard output is connected to an interactive
            terminal (TTY), False otherwise.
        """
        return sys.stdout.isatty()

    def make_rainbow(self, zone: str) -> str:
        """Applies a cycling multi-color ANSI effect to each character.

        Args:
            zone: Text string to format with rainbow colors.

        Returns:
            The input string with alternating ANSI color codes
            prepended to each character (without trailing reset).
        """
        colors = list(self.COLOR_MAP.values())
        counter = 0
        result = ""
        for char in zone:
            if counter >= len(colors) - 1:
                counter = 0
            result += f"{colors[counter]}{char}"
            counter += 1
        return result

    def colorize(
            self, text: str, color_name: str | None, enabled: bool = True
    ) -> str:
        """Wraps text in the ANSI escape sequence matching `color_name`.

        Args:
            text: String content to be colorized.
            color_name: Name of the color from `COLOR_MAP` or `'rainbow'`.
                If None or unrecognized, defaults to reset/plain formatting.
            enabled: Whether color output is active.

        Returns:
            The ANSI-formatted string if `enabled` and `color_name` are
            set, or the unmodified `text` otherwise.
        """
        if not enabled or not color_name:
            return text
        if color_name.lower() == "rainbow":
            return self.make_rainbow(text) + self.RESET
        code = self.COLOR_MAP.get(color_name.lower(), self.RESET)
        return f"{code}{text}{self.RESET}"
