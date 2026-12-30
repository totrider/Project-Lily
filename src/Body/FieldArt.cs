using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// The pictures and numbers of the tiberium event (Art/Pipeline/lily_tiberium.py writes both: assets/data/tiberium.json) and the
/// shader that lights them. A picture never changes; its light map says which pixels are crystal or sap and how much of the
/// halo falls where, so the gleams, the flicker and the breathing halo are made while she runs and never repeat. Art px.
/// </summary>
public static class FieldArt
{
    public sealed record Shape(int Half, int High, int Tall);
    public sealed record Kind(Vector3[] Crystal, Vector3[] Glow, Vector3 Shine);

    static readonly Godot.Collections.Dictionary Data = Read();
    static Shader? _shader;

    /// <summary>A pod's cell, the last row above the ground, and how many pictures its growth has (the last one = cut down).</summary>
    public static readonly Vector2I Cell = Pair("cell");
    public static readonly int Base = Data["base"].AsInt32(), Steps = Data["steps"].AsInt32();
    public static int Full => Steps - 2;
    public static int Cut => Steps - 1;
    public static readonly int[] Deep = Row("deep"), Tree = Row("tree");           // width, height, (base,) count
    public static readonly int TreeDeep = Data["tree_deep"].AsInt32();
    public static readonly Shape[] Shapes = Data["shapes"].AsGodotArray().Select(v => v.AsGodotDictionary())
        .Select(d => new Shape(d["half"].AsInt32(), d["high"].AsInt32(), d["tall"].AsInt32())).ToArray();
    public static readonly Dictionary<string, Kind> Kinds = Data["kinds"].AsGodotDictionary().ToDictionary(p => p.Key.AsString(), p =>
    {
        var d = p.Value.AsGodotDictionary();
        return new Kind(Ramp(d["crystal"]), Ramp(d["glow"]), Rgb(d["shine"].AsString()));
    });

    static Godot.Collections.Dictionary Read() => Json.ParseString(FileAccess.GetFileAsString("res://assets/data/tiberium.json")).AsGodotDictionary();
    static int[] Row(string key) => Data[key].AsGodotArray().Select(v => v.AsInt32()).ToArray();
    static Vector2I Pair(string key) { var r = Row(key); return new Vector2I(r[0], r[1]); }
    static Vector3 Rgb(string hex) { var c = new Color(hex); return new Vector3(c.R, c.G, c.B); }
    static Vector3[] Ramp(Variant v) => v.AsGodotArray().Select(x => Rgb(x.AsString())).ToArray();

    /// <summary>One lit picture of the event: "pod", "deep", "tree" or "treedeep". Null = its art is missing.</summary>
    public static Sprite2D? Sprite(string part, string kind, int number, int cell, bool deep)
    {
        var name = $"tib{part}_{kind}";
        if (BodySprite.Part($"{name}_{number:00}.png") is not { } picture || BodySprite.Part($"{name}-light_{number:00}.png") is not { } light) return null;
        _shader ??= new Shader { Code = Code };
        var look = Kinds[kind];
        var material = new ShaderMaterial { Shader = _shader };
        material.SetShaderParameter("light", light);
        material.SetShaderParameter("crystal", look.Crystal);
        material.SetShaderParameter("sap", look.Glow);
        material.SetShaderParameter("shine", look.Shine);
        material.SetShaderParameter("cell", (float)cell);
        material.SetShaderParameter("ground", (float)(part == "tree" ? Tree[2] : Base));
        material.SetShaderParameter("deep", deep);
        material.SetShaderParameter("depth", (float)Deep[1]);
        return new Sprite2D
        {
            Texture = picture, Material = material, Centered = false, RegionEnabled = true,
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Scale = Vector2.One * BodySprite.ArtScale,
        };
    }

    const string Code = @"shader_type canvas_item;
render_mode unshaded;
uniform sampler2D light : filter_nearest;
uniform vec3 crystal[7];
uniform vec3 sap[7];
uniform vec3 shine;
uniform float cell = 108.0;
uniform float ground = 81.0;
uniform float depth = 20.0;
uniform bool deep = false;
uniform float now = 0.0;
uniform float up = -1.0;       // how far the gleam is up the crystals (below 0 = none)
uniform float strong = 0.0;
uniform float climb = -1.0;    // how far the light is up the deep roots
uniform float breath = 0.92;   // how bright the halo is
uniform float fade = 1.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float smooth_noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
    vec4 c = texture(TEXTURE, UV);
    vec3 l = texture(light, UV).rgb;
    vec2 p = floor(UV / TEXTURE_PIXEL_SIZE);
    p.x = mod(p.x, cell);
    float tone = floor(l.g * 255.0 / 40.0 + 0.5);
    float pulse = 0.0;
    if (deep && climb >= 0.0) {
        float far = abs(p.y - (depth + 2.0 - climb * (depth + 8.0)) + (smooth_noise(p / 5.0) - 0.5) * 3.0);
        pulse = clamp(1.0 - far / 6.5, 0.0, 1.0);
    }
    if (c.a > 0.5) {
        if (l.r > 0.75) {
            float beat = sin(6.2832 * (now * 0.2 + smooth_noise(p / vec2(6.0, 4.0)) * 5.0)) * 0.8
                       + sin(6.2832 * (now * 0.35 + smooth_noise(p / vec2(5.0, 4.0) + 31.0) * 5.0)) * 0.6;
            c.rgb = sap[int(clamp(tone + floor(beat + 0.5), 1.0, deep ? 5.0 : 6.0))];
        } else if (l.r > 0.25) {
            float wave = up >= 0.0 ? up * 1.35 - ((ground - p.y) / 74.0 + mod(p.x, 14.0) / 90.0) : -1.0;
            if (wave > 0.0 && wave < 0.17) tone += 1.0;
            if (wave > 0.04 && wave < 0.12 && strong > 0.75) tone += 1.0;
            c.rgb = crystal[int(clamp(tone, 1.0, 6.0))];
        }
        if (deep) c.rgb = mix(c.rgb, shine, floor(pulse * 3.99) / 3.0 * 0.42);       // subtle: a tint, never a flash
        COLOR = vec4(c.rgb, fade);
    } else {
        float a = deep ? floor(clamp(l.b * (0.8 + pulse), 0.0, 1.0) * 4.0) / 4.0 * 0.32
                       : min(floor(l.b * breath * 5.0) / 5.0 * 0.55, 0.62);
        COLOR = vec4(shine, a * fade);
    }
}";
}
