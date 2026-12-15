import sys


class Color:
    RESET = "\033[0m"
    ERR_COLOR = "\033[1;38;5;1m"

    COLOR_MAP: dict[str, str] = {
        'red': "\033[38;5;9m",
        'cyan': "\033[38;5;51m",
        'blue': "\033[38;5;21m",
        'green': "\033[38;5;2m",
        'yellow': "\033[38;5;11m",
        'orange': "\033[38;5;214m",
        'purple': "\033[38;5;5m",
        'magenta': "\033[38;5;201m",
        'brown': "\033[0;33m",
        'maroon': "\033[38;5;1m",
        'darkred': "\033[38;5;88m",
        'crimson': "\033[38;2;220;20;60m",
        'violet': "\033[38;5;177m",
        'lime': "\033[38;5;10m",
        'gold': "\033[38;5;220m",
        'default': "\033[0m"
    }

    def should_use_colors(self) -> bool:
        return sys.stdout.isatty()

    def make_rainbow(self, zone: str) -> str:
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
        if not enabled or not color_name:
            return text
        if color_name == "rainbow":
            return self.make_rainbow(text) + self.RESET
        code = self.COLOR_MAP.get(color_name.lower(), self.RESET)
        return f"{code}{text}{self.RESET}"
