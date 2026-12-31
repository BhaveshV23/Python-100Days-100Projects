import json
import math
import time
import turtle
from pathlib import Path

WIDTH = 780
HEIGHT = 560
HALF_W = WIDTH // 2
HALF_H = HEIGHT // 2

PADDLE_W = 114
PADDLE_H = 16
PADDLE_Y = -HALF_H + 46
PADDLE_STEP = 14

BALL_SIZE = 14
BASE_SPEED = 360.0
MAX_SPEED = 620.0

BRICK_ROWS = 5
BRICK_COLS = 10
BRICK_GAP = 6
BRICK_SIDE = 24
BRICK_TOP = HALF_H - 76
BRICK_H = 22

ROW_SPEC = [
    ("#DC2626", 50),
    ("#EA580C", 40),
    ("#CA8A04", 30),
    ("#16A34A", 20),
    ("#2563EB", 10),
]

SCORE_FILE = Path(__file__).with_name("breakout_turtle_highscore.json")


def load_high_score() -> int:
    if not SCORE_FILE.exists():
        return 0
    try:
        data = json.loads(SCORE_FILE.read_text(encoding="utf-8"))
        return int(data.get("high_score", 0))
    except (OSError, ValueError, TypeError):
        return 0


def save_high_score(score: int) -> None:
    try:
        SCORE_FILE.write_text(json.dumps({"high_score": score}, indent=2), encoding="utf-8")
    except OSError:
        pass


class TurtleBreakout:
    def __init__(self) -> None:
        self.screen = turtle.Screen()
        self.screen.setup(width=WIDTH, height=HEIGHT)
        self.screen.title("Breakout — Python Turtle")
        self.screen.bgcolor("#0F172A")
        self.screen.tracer(0)

        self.high_score = load_high_score()
        self.score = 0
        self.lives = 3
        self.level = 1
        self.state = "ready"  # ready | playing | paused | gameover

        self.keys: set[str] = set()
        self.paddle_x = 0.0
        self.ball_x = 0.0
        self.ball_y = PADDLE_Y + PADDLE_H / 2 + BALL_SIZE / 2 + 2
        self.ball_vx = 0.0
        self.ball_vy = 0.0
        self.bricks: list[dict] = []

        self._init_turtles()
        self._bind_events()
        self._setup_level(reset_run=True)
        self._loop()

    def _init_turtles(self) -> None:
        self.paddle = turtle.Turtle()
        self.paddle.hideturtle()
        self.paddle.penup()
        self.paddle.speed(0)

        self.ball = turtle.Turtle()
        self.ball.shape("circle")
        self.ball.color("#FACC15")
        self.ball.shapesize(stretch_wid=BALL_SIZE / 20, stretch_len=BALL_SIZE / 20)
        self.ball.penup()
        self.ball.speed(0)

        self.brick_pen = turtle.Turtle()
        self.brick_pen.hideturtle()
        self.brick_pen.penup()
        self.brick_pen.speed(0)

        self.hud_pen = turtle.Turtle()
        self.hud_pen.hideturtle()
        self.hud_pen.penup()
        self.hud_pen.speed(0)

        self.banner_pen = turtle.Turtle()
        self.banner_pen.hideturtle()
        self.banner_pen.penup()
        self.banner_pen.speed(0)

    def _bind_events(self) -> None:
        canvas = self.screen.getcanvas()
        canvas.bind("<Motion>", self._on_mouse_move)
        canvas.bind("<Button-1>", lambda _e: self._on_click())

        self.screen.listen()
        for key in ("Left", "Right", "a", "d", "A", "D"):
            self.screen.onkeypress(lambda k=key.lower(): self.keys.add(k), key)
            self.screen.onkeyrelease(lambda k=key.lower(): self.keys.discard(k), key)

        self.screen.onkey(self._on_space, "space")
        self.screen.onkey(self._on_pause, "p")
        self.screen.onkey(self._on_pause, "P")
        self.screen.onkey(lambda: self._setup_level(reset_run=True), "r")
        self.screen.onkey(lambda: self._setup_level(reset_run=True), "R")

    def _on_mouse_move(self, event) -> None:
        world_x = event.x - HALF_W
        half_p = PADDLE_W / 2
        self.paddle_x = max(-HALF_W + half_p + 10, min(HALF_W - half_p - 10, world_x))
        if self.state == "ready":
            self.ball_x = self.paddle_x

    def _on_click(self) -> None:
        if self.state == "ready":
            self._launch()

    def _on_space(self) -> None:
        if self.state == "ready":
            self._launch()
        elif self.state == "paused":
            self.state = "playing"
        elif self.state == "gameover":
            self._setup_level(reset_run=True)

    def _on_pause(self) -> None:
        if self.state == "playing":
            self.state = "paused"
        elif self.state == "paused":
            self.state = "playing"

    def _launch(self) -> None:
        speed = min(MAX_SPEED, BASE_SPEED + (self.level - 1) * 32.0)
        angle = math.radians(62)
        self.ball_vx = speed * math.cos(angle)
        self.ball_vy = speed * math.sin(angle)
        self.state = "playing"

    def _setup_level(self, reset_run: bool) -> None:
        if reset_run:
            self.score = 0
            self.lives = 3
            self.level = 1

        self.paddle_x = 0.0
        self._reset_ball()
        self._build_bricks()
        self.state = "ready"

    def _reset_ball(self) -> None:
        self.ball_x = self.paddle_x
        self.ball_y = PADDLE_Y + PADDLE_H / 2 + BALL_SIZE / 2 + 2
        self.ball_vx = 0.0
        self.ball_vy = 0.0

    def _build_bricks(self) -> None:
        self.bricks.clear()
        usable_w = WIDTH - 2 * BRICK_SIDE - (BRICK_COLS - 1) * BRICK_GAP
        brick_w = usable_w / BRICK_COLS

        for row in range(BRICK_ROWS):
            color, points = ROW_SPEC[row % len(ROW_SPEC)]
            for col in range(BRICK_COLS):
                left = -HALF_W + BRICK_SIDE + col * (brick_w + BRICK_GAP)
                top = BRICK_TOP - row * (BRICK_H + BRICK_GAP)
                self.bricks.append(
                    {
                        "left": left,
                        "right": left + brick_w,
                        "top": top,
                        "bottom": top - BRICK_H,
                        "color": color,
                        "points": points,
                        "alive": True,
                    }
                )

    def _update(self, dt: float) -> None:
        half_p = PADDLE_W / 2
        move = 0
        if "left" in self.keys or "a" in self.keys:
            move -= 1
        if "right" in self.keys or "d" in self.keys:
            move += 1

        if move != 0:
            self.paddle_x = max(
                -HALF_W + half_p + 10,
                min(HALF_W - half_p - 10, self.paddle_x + move * PADDLE_STEP),
            )

        if self.state == "ready":
            self._reset_ball()
            return

        if self.state != "playing":
            return

        self.ball_x += self.ball_vx * dt
        self.ball_y += self.ball_vy * dt
        r = BALL_SIZE / 2

        # Left / right walls
        if self.ball_x - r <= -HALF_W:
            self.ball_x = -HALF_W + r
            self.ball_vx = abs(self.ball_vx)
        elif self.ball_x + r >= HALF_W:
            self.ball_x = HALF_W - r
            self.ball_vx = -abs(self.ball_vx)

        # Top ceiling (below HUD)
        ceiling = HALF_H - 40
        if self.ball_y + r >= ceiling:
            self.ball_y = ceiling - r
            self.ball_vy = -abs(self.ball_vy)

        # Bottom miss
        if self.ball_y - r < -HALF_H:
            self.lives -= 1
            if self.lives <= 0:
                self.state = "gameover"
            else:
                self._reset_ball()
                self.state = "ready"
            return

        # Paddle bounce with angle control
        p_top = PADDLE_Y + PADDLE_H / 2
        p_bottom = PADDLE_Y - PADDLE_H / 2
        if (
            self.ball_vy < 0
            and self.paddle_x - half_p <= self.ball_x <= self.paddle_x + half_p
            and self.ball_y - r <= p_top
            and self.ball_y + r >= p_bottom
        ):
            offset = max(-0.85, min(0.85, (self.ball_x - self.paddle_x) / half_p))
            bounce_angle = math.radians(90 - offset * 58)
            speed = min(MAX_SPEED, math.hypot(self.ball_vx, self.ball_vy) * 1.02)
            self.ball_vx = speed * math.cos(bounce_angle)
            self.ball_vy = speed * math.sin(bounce_angle)
            self.ball_y = p_top + r + 1

        # Brick collisions
        for brick in self.bricks:
            if not brick["alive"]:
                continue
            closest_x = max(brick["left"], min(self.ball_x, brick["right"]))
            closest_y = max(brick["bottom"], min(self.ball_y, brick["top"]))
            dx = self.ball_x - closest_x
            dy = self.ball_y - closest_y
            if dx * dx + dy * dy <= r * r:
                brick["alive"] = False
                self.score += brick["points"]
                if self.score > self.high_score:
                    self.high_score = self.score
                    save_high_score(self.high_score)

                overlap_l = (self.ball_x + r) - brick["left"]
                overlap_r = brick["right"] - (self.ball_x - r)
                overlap_t = brick["top"] - (self.ball_y - r)
                overlap_b = (self.ball_y + r) - brick["bottom"]
                if min(overlap_l, overlap_r) < min(overlap_t, overlap_b):
                    self.ball_vx = -self.ball_vx
                else:
                    self.ball_vy = -self.ball_vy
                break

        # Clear wave -> next level
        if all(not b["alive"] for b in self.bricks):
            self.level += 1
            self.lives = min(5, self.lives + 1)
            self._build_bricks()
            self._reset_ball()
            self.state = "ready"

    def _draw_rect(self, pen: turtle.Turtle, left: float, bottom: float, width: float, height: float, color: str) -> None:
        pen.goto(left, bottom)
        pen.fillcolor(color)
        pen.pencolor("#0F172A")
        pen.begin_fill()
        for _ in range(2):
            pen.forward(width)
            pen.left(90)
            pen.forward(height)
            pen.left(90)
        pen.end_fill()

    def _render(self) -> None:
        # Paddle
        self.paddle.clear()
        self._draw_rect(
            self.paddle,
            self.paddle_x - PADDLE_W / 2,
            PADDLE_Y - PADDLE_H / 2,
            PADDLE_W,
            PADDLE_H,
            "#E2E8F0",
        )

        # Ball
        self.ball.goto(self.ball_x, self.ball_y)

        # Bricks
        self.brick_pen.clear()
        for brick in self.bricks:
            if brick["alive"]:
                self._draw_rect(
                    self.brick_pen,
                    brick["left"],
                    brick["bottom"],
                    brick["right"] - brick["left"],
                    brick["top"] - brick["bottom"],
                    brick["color"],
                )

        # HUD
        self.hud_pen.clear()
        self._draw_rect(self.hud_pen, -HALF_W, HALF_H - 38, WIDTH, 38, "#020617")
        self.hud_pen.pencolor("#F8FAFC")
        self.hud_pen.goto(-HALF_W + 18, HALF_H - 27)
        self.hud_pen.write(f"SCORE: {self.score}", font=("Consolas", 12, "bold"))

        self.hud_pen.pencolor("#38BDF8")
        self.hud_pen.goto(0, HALF_H - 27)
        self.hud_pen.write(
            f"LEVEL {self.level}  |  BEST: {self.high_score}",
            align="center",
            font=("Consolas", 12, "bold"),
        )

        self.hud_pen.pencolor("#F43F5E")
        self.hud_pen.goto(HALF_W - 18, HALF_H - 27)
        hearts = "♥ " * max(0, self.lives)
        self.hud_pen.write(f"LIVES: {hearts.strip()}", align="right", font=("Consolas", 12, "bold"))

        # Banners
        self.banner_pen.clear()
        if self.state == "ready":
            self._draw_banner("BREAKOUT", "Mouse or Left/Right (A/D)  •  Click or Space to Launch")
        elif self.state == "paused":
            self._draw_banner("PAUSED", "Press P or Space to resume  •  R to restart")
        elif self.state == "gameover":
            self._draw_banner("GAME OVER", f"Final Score: {self.score}  •  Press Space or R to retry")

        self.screen.update()

    def _draw_banner(self, title: str, subtitle: str) -> None:
        self._draw_rect(self.banner_pen, -270, -54, 540, 108, "#020617")
        self.banner_pen.pencolor("#F8FAFC")
        self.banner_pen.goto(0, 6)
        self.banner_pen.write(title, align="center", font=("Segoe UI", 22, "bold"))
        self.banner_pen.pencolor("#CBD5E1")
        self.banner_pen.goto(0, -28)
        self.banner_pen.write(subtitle, align="center", font=("Segoe UI", 11, "normal"))

    def _loop(self) -> None:
        prev = time.perf_counter()
        while True:
            now = time.perf_counter()
            dt = min(0.05, now - prev)
            prev = now
            try:
                self._update(dt)
                self._render()
            except turtle.Terminator:
                break
            time.sleep(1 / 60)


def main() -> None:
    TurtleBreakout()


if __name__ == "__main__":
    main()