using System;
using System.Collections.Generic;
using System.Globalization;

namespace Lily.Behavior;

/// <summary>
/// The Chinese calendar, as far as she needs it: when its new year falls, how far off a date is from it, and which animal's year it
/// is. Reckoned here (no internet), up to the year 2100; after that no day is a festival, but the animals go on.
/// </summary>
public static class LunarYear
{
    static readonly ChineseLunisolarCalendar Calendar = new();

    /// <summary>The twelve animals in their order.</summary>
    public static readonly IReadOnlyList<string> Animals = new[]
        { "rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig" };

    /// <summary>The first day of the Chinese year that begins in this year (between 21 January and 21 February); null when it is out of reach.</summary>
    public static DateTime? NewYear(int year) => year is >= 1902 and <= 2100 ? Calendar.ToDateTime(year, 1, 1, 0, 0, 0, 0) : null;

    /// <summary>Days since this year's new year: -1 = its eve, 0 = the day itself, 14 = the Lantern Festival.</summary>
    public static int? Day(DateTime date) => NewYear(date.Year) is { } first ? (date.Date - first).Days : null;

    /// <summary>Is the date between these two days of the festival (both included)?</summary>
    public static bool Within(DateTime date, int from, int to) => Day(date) is { } day && day >= from && day <= to;

    /// <summary>The year whose animal rules: the eve already counts to the new one, as everyone is celebrating it.</summary>
    static int YearOf(DateTime date) => (Day(date) ?? date.DayOfYear - 32) >= -1 ? date.Year : date.Year - 1;

    /// <summary>Whose year it is.</summary>
    public static string Animal(DateTime date) => Animals[(YearOf(date) + 8) % 12];

    /// <summary>How many years until this animal's next year (0 = it is this one).</summary>
    public static int YearsUntil(string animal, DateTime date)
    {
        for (var n = 0; n < 12; n++)
            if (Animals[(YearOf(date) + 8 + n) % 12] == animal) return n;
        return -1;
    }

    /// <summary>The first day of this animal's year: the one that rules now, or its next.</summary>
    public static DateTime? NextOf(string animal, DateTime date) => YearsUntil(animal, date) is >= 0 and var n ? NewYear(YearOf(date) + n) : null;
}
