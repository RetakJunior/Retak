extends Node

# Short effects generated in memory. No audio assets to import.
func _ready():
    var rng := RandomNumberGenerator.new()
    rng.seed = 71
    for label in ["Key", "Wood", "Water"]:
        var speaker := AudioStreamPlayer.new()
        speaker.name = label
        var sample := AudioStreamWAV.new()
        sample.format = AudioStreamWAV.FORMAT_16_BITS
        sample.mix_rate = 22050
        var data := PackedByteArray()
        var size := 11025 if label=="Water" else 5100
        data.resize(size*2)
        var filtered := 0.0
        for i in size:
            var t := float(i)/sample.mix_rate
            var noise := rng.randf_range(-1.0,1.0)
            filtered = lerp(filtered,noise,0.23)
            var v = filtered*sin(21*t)*exp(-3*t)
            if label=="Key": v = sin(8100*t+8000*t*t)*exp(-20*t)*0.36
            if label=="Wood": v = (sin(t*430)+noise)*exp(-35*t)*0.44
            data.encode_s16(i*2,int(v*22000))
        sample.data = data
        speaker.stream = sample
        add_child(speaker)
    var pulse := AnimationPlayer.new()
    pulse.name = "Motion"
    var lib := AnimationLibrary.new()
    var clip := Animation.new()
    clip.length = 0.52
    var idx := clip.add_track(Animation.TYPE_VALUE)
    clip.track_set_path(idx,NodePath("../HUD/Notice:modulate"))
    clip.track_insert_key(idx,0,Color("fff8c8",0.25))
    clip.track_insert_key(idx,0.18,Color.WHITE)
    clip.track_insert_key(idx,0.52,Color.WHITE)
    lib.add_animation("pulse",clip)
    pulse.add_animation_library("",lib)
    add_child(pulse)
