extends Node3D

var materials := {}
var door: Node3D
var tail: Node3D
var paws := []
var fox: Node3D

func block(parent, pos:Vector3, size:Vector3, color:String):
    if not materials.has(color):
        var mat := StandardMaterial3D.new()
        mat.albedo_color = Color(color)
        mat.roughness = 0.9
        materials[color] = mat
    var mesh := MeshInstance3D.new()
    mesh.mesh = BoxMesh.new()
    mesh.mesh.size = size
    mesh.material_override = materials[color]
    mesh.position = pos
    parent.add_child(mesh)
    return mesh

func landscape():
    var camera := Camera3D.new()
    camera.name = "View"
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    camera.keep_aspect = Camera3D.KEEP_WIDTH
    camera.size = 20.3
    camera.position = Vector3(0,14.7,19.5)
    camera.rotation_degrees.x = -34.5
    camera.environment = Environment.new()
    camera.environment.background_mode = Environment.BG_COLOR
    camera.environment.background_color = Color("555782")
    camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    camera.environment.ambient_light_color = Color("ffe0f3")
    camera.environment.ambient_light_energy = 0.42
    add_child(camera)
    var sun := DirectionalLight3D.new()
    sun.rotation_degrees = Vector3(-49,-32,0)
    sun.light_color = Color("fff1be")
    sun.light_energy = 0.83
    sun.shadow_enabled = true
    add_child(sun)
    var rng := RandomNumberGenerator.new()
    rng.seed = 730
    for i in 65:
        var x = rng.randf_range(-12,12)
        var z = rng.randf_range(-9,-5) if i<52 else rng.randf_range(0,4)
        if i>=52: x = sign(x)*rng.randf_range(9.1,11)
        var s = rng.randf_range(0.55,1.3)
        block(self,Vector3(x,0,z),Vector3(0.3,3.8,0.3),"392841")
        for j in 3:
            var k = (1.55-0.38*j)*s
            var leaf = block(self,Vector3(x,(1.35+j*0.85)*s,z),Vector3(k,1.1*s,k),
                ["193751","1e5561","347574"][j])
            leaf.rotation_degrees.y = 45
    for i in 32:
        var x = rng.randf_range(-8.7,8.7)
        var z = rng.randf_range(2.8,3.9) if i%2 else rng.randf_range(-3.9,-2.8)
        if x>4 and z<0: continue
        var h = rng.randf_range(0.13,0.38)
        block(self,Vector3(x,h/2,z),Vector3(0.22,h,0.22),"33705d")
        block(self,Vector3(x,h,z),Vector3(0.15,0.13,0.15),"ffb455" if i%3 else "ffe2d9")
    for i in 38:
        var x = rng.randf_range(-8.7,8.7)
        var z = rng.randf_range(-3.55,3.55)
        block(self,Vector3(x,0.015,z),Vector3(0.32,0.02,0.12),"91bf7b")
    for x in range(-8,9):
        block(self,Vector3(x,0.025,0),Vector3(0.94,0.04,1.25),"ac8564")
    for z in [-1,-2]:
        block(self,Vector3(6,0.025,z),Vector3(1.25,0.04,0.94),"ac8564")
    for x in [4.8,7.2]:
        block(self,Vector3(x,1.38,-2.55),Vector3(0.48,2.8,0.6),"704450")
        block(self,Vector3(x,0.3,-2.55),Vector3(0.66,0.6,0.8),"665478")
        block(self,Vector3(x,2.24,-2.1),Vector3(0.3,0.5,0.25),"ffb54c")
    block(self,Vector3(6,2.85,-2.55),Vector3(3.6,0.4,1.25),"253652")
    block(self,Vector3(6,3.10,-2.55),Vector3(3.2,0.2,0.85),"477080")
    door = Node3D.new()
    add_child(door)
    for x in 6:
        block(door,Vector3(5.2+x*0.32,1.3,-2.55),Vector3(0.30,2.6,0.25),"bc603d")
    for y in [0.35,2.2]:
        block(door,Vector3(6,y,-2.39),Vector3(1.93,0.12,0.12),"6c3545")
    block(door,Vector3(6,1.25,-2.37),Vector3(0.4,0.4,0.12),"ffce55").rotation_degrees.z = 45

func make_fox(body):
    fox = Node3D.new()
    body.add_child(fox)
    var orange = "f75e21"
    block(fox,Vector3(-0.08,0.42,0),Vector3(0.70,0.38,0.42),orange)
    block(fox,Vector3(0.26,0.65,0),Vector3(0.52,0.44,0.58),orange)
    block(fox,Vector3(0.34,0.50,0),Vector3(0.50,0.18,0.59),"fff1cd")
    block(fox,Vector3(0.60,0.56,0),Vector3(0.12,0.1,0.18),"241935")
    for side in [-1,1]:
        block(fox,Vector3(0.37,0.68,side*0.29),Vector3(0.08,0.11,0.03),"281b36")
        block(fox,Vector3(0.15,0.93,side*0.20),Vector3(0.17,0.21,0.16),orange)
        for x in [-0.29,0.17]:
            paws.append(block(fox,Vector3(x,0.14,side*0.13),Vector3(0.16,0.28,0.13),"52293b"))
    tail = Node3D.new()
    tail.position = Vector3(-0.36,0.4,0)
    fox.add_child(tail)
    block(tail,Vector3(-0.25,0,0),Vector3(0.54,0.24,0.24),orange)
    block(tail,Vector3(-0.58,0,0),Vector3(0.18,0.24,0.24),"fff1cd")

func animate(body, t):
    var v = body.velocity
    if Vector2(v.x,v.z).length()>0.1:
        fox.rotation.y = atan2(-v.z,v.x)
        for i in 4:
            paws[i].position.y = 0.14+0.09*sin(t*20)*[1,-1,-1,1][i]
    tail.rotation.z = -0.5+0.15*sin(t*7)
