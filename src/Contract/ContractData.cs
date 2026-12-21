using System;
using System.Collections.Generic;
using Godot;
using GDict = Godot.Collections.Dictionary;
using GArray = Godot.Collections.Array;

namespace Lily.Contract;

/// <summary>One line of the contract: a required clause, an information clause, a tick box or a choice.</summary>
public sealed class ContractClause
{
    public string Id = "";
    public string Kind = "tick";          // required | info | tick | choice
    public string Title = "";
    public string Text = "";
    public string Meaning = "";           // what it really switches on (for settings and code, not shown on the scroll)
    public bool Default;
    public string Confirm = "";           // "adult": ticking it asks for an 18+ confirmation first
    public List<(string Id, string Label)> Options = new();
    public string DefaultOption = "";
    public string FieldId = "";           // a text line under the clause (the weather clause's town); empty = none
    public string FieldLabel = "";
    public string FieldHint = "";
    public string FieldDefault = "";      // what the line holds until something is written on it
    public int FieldMax = 60;
    /// <summary>A tick box beside the line that hands the line's job to the computer (the town found from the network address). Kept in <see cref="ContractState.Ticks"/> under this id; empty = none.</summary>
    public string FieldAutoId = "";
    public string FieldAutoLabel = "";
    public bool FieldAutoDefault;
    /// <summary>Words offered under the line; a click writes one. <c>The</c>: the scroll says "the Big One" for it (a name gets no "the").</summary>
    public List<(string Text, bool The)> FieldSuggestions = new();
    public string SelectId = "";          // a drop-down under the clause (what she calls other people); empty = none
    public string SelectLabel = "";
    public string SelectDefault = "";
    /// <summary>The drop-down's choices: a word for one of them and for several.</summary>
    public List<(string Id, string One, string Many)> SelectOptions = new();
}

/// <summary>The words of the contract, loaded from assets/data/contract.json so they can be edited without touching code.</summary>
public sealed class ContractText
{
    public string Title = "", WitnessNote = "", Preamble = "", SignatureTitle = "", SignatureText = "", Witness = "", AdultConfirm = "";
    public List<ContractClause> Clauses = new();

    public static ContractText Load(string path = "res://assets/data/contract.json")
    {
        var root = Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary();
        var t = new ContractText
        {
            Title = Str(root, "title"), WitnessNote = Str(root, "witness_note"), Preamble = Str(root, "preamble"),
            SignatureTitle = Str(root, "signature_title"), SignatureText = Str(root, "signature_text"),
            Witness = Str(root, "witness"), AdultConfirm = Str(root, "adult_confirm"),
        };
        foreach (var c in root["clauses"].AsGodotArray())
        {
            var d = c.AsGodotDictionary();
            var clause = new ContractClause
            {
                Id = Str(d, "id"), Kind = Str(d, "kind"), Title = Str(d, "title"), Text = Str(d, "text"), Meaning = Str(d, "meaning"),
                Default = d.ContainsKey("default") && d["default"].AsBool(), Confirm = Str(d, "confirm"), DefaultOption = Str(d, "default_option"),
            };
            if (d.ContainsKey("field"))
            {
                var fd = d["field"].AsGodotDictionary();
                clause.FieldId = Str(fd, "id");
                clause.FieldLabel = Str(fd, "label");
                clause.FieldHint = Str(fd, "hint");
                clause.FieldDefault = Str(fd, "default");
                if (fd.ContainsKey("max")) clause.FieldMax = fd["max"].AsInt32();
                if (fd.ContainsKey("auto"))
                {
                    var ad = fd["auto"].AsGodotDictionary();
                    clause.FieldAutoId = Str(ad, "id");
                    clause.FieldAutoLabel = Str(ad, "label");
                    clause.FieldAutoDefault = ad.ContainsKey("default") && ad["default"].AsBool();
                }
                if (fd.ContainsKey("suggestions"))
                    foreach (var sg in fd["suggestions"].AsGodotArray())
                    {
                        var sd = sg.AsGodotDictionary();
                        clause.FieldSuggestions.Add((Str(sd, "text"), sd.ContainsKey("the") && sd["the"].AsBool()));
                    }
            }
            if (d.ContainsKey("select"))
            {
                var sel = d["select"].AsGodotDictionary();
                clause.SelectId = Str(sel, "id");
                clause.SelectLabel = Str(sel, "label");
                clause.SelectDefault = Str(sel, "default");
                foreach (var o in sel["options"].AsGodotArray())
                {
                    var od = o.AsGodotDictionary();
                    clause.SelectOptions.Add((Str(od, "id"), Str(od, "one"), Str(od, "many")));
                }
            }
            if (d.ContainsKey("options"))
                foreach (var o in d["options"].AsGodotArray())
                {
                    var od = o.AsGodotDictionary();
                    clause.Options.Add((Str(od, "id"), Str(od, "label")));
                }
            t.Clauses.Add(clause);
        }
        return t;
    }

    static string Str(GDict d, string key) => d.ContainsKey(key) ? d[key].AsString() : "";
}

/// <summary>
/// What the user chose and signed. Saved in her user data folder (not next to the program) as JSON: the tick boxes, the mischief
/// level, and the signature as strokes (points relative to the signature pad, so it can be redrawn at any size).
/// </summary>
public sealed class ContractState
{
    public static string DefaultPath = "user://contract.json";

    public Dictionary<string, bool> Ticks = new();
    public Dictionary<string, string> Choices = new();
    public Dictionary<string, string> Fields = new();      // typed-in text (the town for the weather clause)
    public List<List<Vector2>> Strokes = new();
    public float PadAspect = 4f;          // width / height of the pad the signature was drawn on
    public bool Signed;
    public string SignedAt = "";

    public static bool Exists(string? path = null) => FileAccess.FileExists(path ?? DefaultPath);

    /// <summary>The saved state, or a fresh one (every optional box off, every choice at its default) if there is none.</summary>
    public static ContractState LoadOrNew(ContractText text, string? path = null)
    {
        var s = new ContractState();
        path ??= DefaultPath;
        if (FileAccess.FileExists(path) && Json.ParseString(FileAccess.GetFileAsString(path)).Obj is GDict d)
        {
            if (d.ContainsKey("ticks")) foreach (var k in d["ticks"].AsGodotDictionary()) s.Ticks[k.Key.AsString()] = k.Value.AsBool();
            if (d.ContainsKey("choices")) foreach (var k in d["choices"].AsGodotDictionary()) s.Choices[k.Key.AsString()] = k.Value.AsString();
            if (d.ContainsKey("fields")) foreach (var k in d["fields"].AsGodotDictionary()) s.Fields[k.Key.AsString()] = k.Value.AsString();
            if (d.ContainsKey("strokes"))
                foreach (var stroke in d["strokes"].AsGodotArray())
                {
                    var pts = new List<Vector2>();
                    foreach (var p in stroke.AsGodotArray()) { var a = p.AsGodotArray(); pts.Add(new Vector2((float)a[0].AsDouble(), (float)a[1].AsDouble())); }
                    s.Strokes.Add(pts);
                }
            if (d.ContainsKey("pad_aspect")) s.PadAspect = (float)d["pad_aspect"].AsDouble();
            s.Signed = d.ContainsKey("signed") && d["signed"].AsBool();
            if (d.ContainsKey("signed_at")) s.SignedAt = d["signed_at"].AsString();
        }
        foreach (var c in text.Clauses)
        {
            if (c.Kind == "tick" && !s.Ticks.ContainsKey(c.Id)) s.Ticks[c.Id] = c.Default;
            // a town someone already wrote stays what they chose: the automatic lookup is never switched on behind an older contract's back
            if (c.FieldAutoId != "" && !s.Ticks.ContainsKey(c.FieldAutoId)) s.Ticks[c.FieldAutoId] = c.FieldAutoDefault && s.Field(c.FieldId).Length == 0;
            if (c.Kind == "choice" && !s.Choices.ContainsKey(c.Id)) s.Choices[c.Id] = c.DefaultOption;
            if (c.SelectId != "" && !c.SelectOptions.Exists(o => o.Id == s.Choices.GetValueOrDefault(c.SelectId))) s.Choices[c.SelectId] = c.SelectDefault;
        }
        return s;
    }

    public void Save(string? path = null)
    {
        var d = new GDict { ["signed"] = Signed, ["signed_at"] = SignedAt, ["pad_aspect"] = PadAspect };
        var ticks = new GDict();
        foreach (var (k, v) in Ticks) ticks[k] = v;
        var choices = new GDict();
        foreach (var (k, v) in Choices) choices[k] = v;
        var strokes = new GArray();
        foreach (var stroke in Strokes)
        {
            var pts = new GArray();
            foreach (var p in stroke) pts.Add(new GArray { Math.Round(p.X, 4), Math.Round(p.Y, 4) });
            strokes.Add(pts);
        }
        var fields = new GDict();
        foreach (var (k, v) in Fields) fields[k] = v;
        d["fields"] = fields;
        d["ticks"] = ticks;
        d["choices"] = choices;
        d["strokes"] = strokes;
        using var f = FileAccess.Open(path ?? DefaultPath, FileAccess.ModeFlags.Write);
        f.StoreString(Json.Stringify(d, "  "));
    }

    public bool Allows(string clauseId) => Ticks.TryGetValue(clauseId, out var on) && on;

    public string Field(string id) => Fields.GetValueOrDefault(id)?.Trim() ?? "";
}
