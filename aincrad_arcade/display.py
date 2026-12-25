"""Постоянный виртуальный экран и независимое масштабирование на монитор."""

from dataclasses import dataclass

from arcade.gl import geometry

from .theme import H, W


@dataclass(frozen=True)
class Viewport:
    x: int
    y: int
    w: int
    h: int

    @classmethod
    def fit(cls, width, height):
        scale = min(width / W, height / H)
        w, h = max(1, round(W * scale)), max(1, round(H * scale))
        return cls((width - w) // 2, (height - h) // 2, w, h)

    def logical(self, x, y):
        return ((x - self.x) * W / self.w, (y - self.y) * H / self.h)


class Display:
    """Пиксельный мир в постоянном буфере; интерфейс рисуется поверх на мониторе."""

    def __init__(self, window):
        self.window = window
        self.ctx = window.ctx
        self.texture = self.ctx.texture(
            (W, H), components=4, filter=(self.ctx.NEAREST, self.ctx.NEAREST)
        )
        self.target = self.ctx.framebuffer(color_attachments=[self.texture])
        self.quad = geometry.quad_2d_fs()
        self.program = self.ctx.program(
            vertex_shader="""
            #version 330
            in vec2 in_vert;
            in vec2 in_uv;
            out vec2 uv;
            void main(){ gl_Position=vec4(in_vert,0,1); uv=in_uv; }
        """,
            fragment_shader="""
            #version 330
            uniform sampler2D frame_tex;
            in vec2 uv;
            out vec4 color;
            void main(){ color=vec4(texture(frame_tex,uv).rgb,1); }
        """,
        )
        self.program["frame_tex"] = 0

    def begin(self, color):
        self.target.use()
        self.ctx.scissor = None
        self.ctx.viewport = (0, 0, W, H)
        self.target.clear(color=color)

    def present(self):
        # Framebuffer size, not window points: correct on HiDPI displays.
        width, height = self.window.get_framebuffer_size()
        if width <= 0 or height <= 0:
            return
        vp = Viewport.fit(width, height)
        self.ctx.screen.use()
        self.ctx.scissor = None
        self.ctx.viewport = (0, 0, width, height)
        self.ctx.screen.clear(color=(5, 10, 14))
        self.ctx.viewport = (vp.x, vp.y, vp.w, vp.h)
        self.texture.use(0)
        with self.ctx.enabled_only():
            self.quad.render(self.program)
        self.ctx.viewport = (0, 0, width, height)
        return vp

    def input(self, x, y):
        width, height = self.window.get_framebuffer_size()
        ww, wh = self.window.get_size()
        if not ww or not wh or not width or not height:
            return (-1, -1)
        return Viewport.fit(width, height).logical(x * width / ww, y * height / wh)

    def toggle(self):
        # No custom video mode; native monitor resolution. Resources are retained.
        self.window.set_fullscreen(not self.window.fullscreen)
