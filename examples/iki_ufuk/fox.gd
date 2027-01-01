extends Node2D

const COAT = [
    "          r   r ",
    "          or ro ",
    "          owwoo ",
    "         oooooor",
    " ww      oookook",
    " wwwr    wwwwwwk",
    "  worroooowwww  ",
    "   roooooooww   ",
    "    rroooooo    ",
    "     rr   or    ",
    "     kk   kk    "
]
const PALETTE = {"r":"b43b36", "o":"ff782b", "w":"fff4ce", "k":"231e39"}
var stride := 0.0

func _process(delta):
    var speed: float = get_parent().velocity.x
    if abs(speed)>1:
        scale.x = sign(speed)
        stride += delta*20
    else:
        stride = 0
    queue_redraw()

func _draw():
    var pixels := []
    for y in COAT.size():
        for x in COAT[y].length():
            var c = COAT[y][x]
            if c == " ": continue
            var dx = 0
            if y>8: dx = round(sin(stride)*(1 if x<8 else -1))
            var dy = round(sin(stride)*0.7) if x<5 else 0
            var rect = Rect2((x-10+dx)*5,(y-11+dy)*5,5,5)
            draw_rect(rect.grow(2),Color("3a253b"))
            pixels.append([rect, Color(PALETTE[c])])
    for pixel in pixels:
        draw_rect(pixel[0],pixel[1])
