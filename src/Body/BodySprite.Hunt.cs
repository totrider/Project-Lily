using Godot;

namespace Lily.Body;

// Ducking down behind something that stands in front of her (the bush of the hunting trap): she is drawn lower in her window and
// cut off at the ground. The window and its region stay as they are, so nothing can flash.
public partial class BodySprite
{
    bool _sunk;

    /// <summary>How far down she is drawn (px); 0 = standing as ever.</summary>
    public float Sunk { get; private set; }

    public void SinkBehind(float down)
    {
        if (down <= 0.5f)
        {
            if (!_sunk) return;
            _sunk = false;
            Sunk = 0;
            ClipContents = false;
            (Position, Size) = (Vector2.Zero, WindowSize);
            return;
        }
        _sunk = true;
        Sunk = Mathf.Round(down);
        ClipContents = true;
        Position = new Vector2(0, Sunk);
        Size = new Vector2(WindowSize.X, Mathf.Max(1, FeetY - Sunk - 5 * ArtScale));        // (a bush is open at the very bottom)
    }
}
