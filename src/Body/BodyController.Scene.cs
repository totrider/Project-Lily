using System;
using Godot;

namespace Lily.Body;

// Scenes: the moments in which she cannot be picked up, because it would make no sense or lose what she is in the middle of
// (swallowed by a plant, up a beanstalk). Whoever runs such a moment locks it with BeginScene and opens it again with EndScene;
// only the moment itself, not the walk there. Everything that is not a grab (hiding her, quitting, a full-screen program) cuts
// through as always, by way of StopTween. A settings tick lets a grab through as well.
public partial class BodyController
{
    /// <summary>
    /// <see cref="Longest"/>: seconds after which the lock gives way by itself, so that a fault can never leave her stuck.
    /// <see cref="Tug"/>: the user takes hold of her all the same (true) and lets go again (false); null = she only squirms.
    /// <see cref="Cut"/>: the scene was cut short; the owner puts everything of its own away here and pays what it owes her.
    /// </summary>
    public sealed record Scene(string Name, double Longest, Action<bool>? Tug = null, Action? Cut = null);

    Scene? _scene;
    Timer? _sceneLimit;
    bool _tugging;

    /// <summary>The scene she is in; "" = none.</summary>
    public string SceneName => _scene?.Name ?? "";
    public bool InScene => _scene != null;
    /// <summary>The user's choice: a grab ends a scene instead of being refused.</summary>
    public bool GrabInScenes { get; set; }
    /// <summary>The user tried to pick her up in a scene and could not.</summary>
    public event Action? SceneTugged;

    /// <summary>
    /// Locks her in a scene. False if she is hidden, held or in one already. What stops her other doings (StopTween, so also
    /// a throw or a fall) cuts the scene: an owner that goes on to one of those ends the scene first.
    /// </summary>
    public bool BeginScene(Scene scene)
    {
        if (Asleep || State == BodyState.Carried || _scene != null) return false;
        _scene = scene;
        if (_sceneLimit == null)
        {
            _sceneLimit = new Timer { OneShot = true };
            _sceneLimit.Timeout += SceneOverdue;
            AddChild(_sceneLimit);
        }
        _sceneLimit.Start(scene.Longest);
        return true;
    }

    /// <summary>The scene has come to its own end.</summary>
    public void EndScene()
    {
        _scene = null;
        _tugging = false;
        _sceneLimit?.Stop();
    }

    void CutScene()
    {
        if (_scene is not { } scene) return;
        EndScene();
        scene.Cut?.Invoke();
    }

    void SceneOverdue()
    {
        if (_scene == null) return;
        GD.PushWarning($"Lily: the scene '{_scene.Name}' did not end by itself");
        StopTween();
        UpdateAnimation();
        if (State is BodyState.Ground or BodyState.Hopping && _win.Position.Y != GroundY()) Fall();
        else ScheduleWander();
    }

    /// <summary>The user takes hold of her: she is picked up, or, locked in a scene, only tugged at. True if she is held now.</summary>
    public bool Grab()
    {
        if (_scene is not { } scene || GrabInScenes) { BeginCarry(); return true; }
        _tugging = true;
        if (scene.Tug != null) scene.Tug(true);
        else Bounce();
        SceneTugged?.Invoke();
        return false;
    }

    /// <summary>The user lets go of her.</summary>
    public void LetGo()
    {
        if (_tugging) { _tugging = false; _scene?.Tug?.Invoke(false); }
        EndCarry();
    }

    /// <summary>Debug: a scene of nothing but the lock, to try grabbing her in.</summary>
    public string DebugScene(double seconds = 10)
    {
        if (InScene) return $"she is in a scene already ({SceneName})";
        if (!IdleOnGround) return "she has to stand on the ground, doing nothing else";
        StopTween();
        UpdateAnimation();
        _wander.Stop();
        BeginScene(new Scene("debug", seconds + 5));
        _tween = CreateTween();
        _tween.TweenInterval(seconds);
        _tween.TweenCallback(Callable.From(() => { EndScene(); ScheduleWander(); }));
        return $"locked in a scene for {seconds:0} seconds: try to pick her up";
    }
}
