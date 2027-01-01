"""Small editable game. Godot owns the scene, Retak owns the behavior."""

FILES = {
    "project.godot": """config_version=5
[application]
config/name="Retak"
run/main_scene="res://main.tscn"
[display]
window/size/viewport_width=960
window/size/viewport_height=540
[rendering]
renderer/rendering_method="gl_compatibility"
environment/defaults/default_clear_color=Color(0.09, 0.12, 0.23, 1)
""",
    "main.tscn": """[gd_scene load_steps=5 format=3]

[ext_resource type="Script" path="res://world.gd" id="1"]

[sub_resource type="RectangleShape2D" id="player"]
size = Vector2(40, 40)

[sub_resource type="RectangleShape2D" id="wall"]
size = Vector2(36, 240)

[sub_resource type="RectangleShape2D" id="ground"]
size = Vector2(960, 70)

[node name="World" type="Node2D"]
script = ExtResource("1")

[node name="Sky" type="Polygon2D" parent="."]
color = Color(0.13, 0.13, 0.29, 1)
polygon = PackedVector2Array(0,0,960,0,960,540,0,540)
z_index = -5

[node name="Hills" type="Polygon2D" parent="Sky"]
color = Color(0.26,0.24,0.45,1)
polygon = PackedVector2Array(0,350,195,140,322,272,456,180,632,344,822,130,960,238,960,500,0,500)

[node name="Ridge" type="Polygon2D" parent="Sky"]
color = Color(0.18,0.18,0.36,1)
polygon = PackedVector2Array(0,255,230,405,323,327,438,392,640,275,845,415,960,341,960,500,0,500)

[node name="Ground" type="StaticBody2D" parent="."]
position = Vector2(480,505)

[node name="Body" type="CollisionShape2D" parent="Ground"]
shape = SubResource("ground")

[node name="Sprite" type="Polygon2D" parent="Ground"]
color = Color(0.06,0.09,0.18,1)
polygon = PackedVector2Array(-480,-35,480,-35,480,35,-480,35)

[node name="Edge" type="Polygon2D" parent="Ground"]
color = Color(0.46,0.82,0.77,1)
polygon = PackedVector2Array(-480,-35,480,-35,480,-27,-480,-27)

[node name="Player" type="CharacterBody2D" parent="."]
position = Vector2(180, 450)

[node name="Body" type="CollisionShape2D" parent="Player"]
shape = SubResource("player")

[node name="Sprite" type="Polygon2D" parent="Player"]
color = Color(1, 0.48, 0.2, 1)
polygon = PackedVector2Array(-20, -20, 20, -20, 20, 20, -20, 20)

[node name="Wall" type="StaticBody2D" parent="."]
position = Vector2(710, 350)

[node name="Body" type="CollisionShape2D" parent="Wall"]
shape = SubResource("wall")

[node name="Sprite" type="Polygon2D" parent="Wall"]
color = Color(0.2, 0.8, 0.7, 1)
polygon = PackedVector2Array(-18, -120, 18, -120, 18, 120, -18, 120)

[node name="Hint" type="Label" parent="."]
offset_left = 32.0
offset_top = 32.0
text = "Oklarla ilerle, boşlukla zıpla ve turkuaz duvara dokun."
""",
    "world.gd": """extends "res://.retak/host.gd"

func _ready():
    triggered.connect(func(event):
        if event == "quit": get_tree().quit()
        if event == "touch":
            $Hint.text = "Temas algılandı!"
            $Wall/Sprite.color = Color("ffdb67"))
    super()
""",
    "main.rtk": """import retak.game as game

def physics(dt: float) {
    if (game.pressed("ui_cancel")) { game.trigger("quit") }
    player = game.node("Player")
    speed = game.axis("ui_left", "ui_right") * 260.0
    x = game.position2(player).x
    if ((x <= 20.0 and speed < 0.0) or (x >= 940.0 and speed > 0.0)) {
        speed = 0.0
    }
    y = game.velocity2(player).y + 1280.0 * dt
    if (game.grounded(player) and game.pressed("ui_accept")) {
        y = -580.0
    }
    game.move2(player, game.Vec2(speed, y))
    if (game.on_wall(player)) {
        game.trigger("touch")
    }
}
""",
}


def init(root):
    if root.is_symlink() or (root.exists() and (not root.is_dir() or any(root.iterdir()))):
        raise ValueError("oyun projesi için boş bir dizin seçin")
    root.mkdir(parents=True, exist_ok=True)
    for name, content in FILES.items():
        with (root / name).open("x", encoding="utf-8") as target:
            target.write(content)
    print(f"{root} hazır. Proje dizininde retak game run çalıştırın.")
    return 0
