using System.Globalization;

namespace Api;

/// <summary>
/// Parses explicit date/time bounds for the consumption endpoint.
/// Strings without a timezone are interpreted as UTC (e.g. "2026-11-01" -> 2026-11-01T00:00:00Z).
/// </summary>
public static class DateRangeParser
{
    public static bool TryParseUtc(string? value, out long unixSeconds)
    {
        unixSeconds = 0;

        if (string.IsNullOrWhiteSpace(value))
        {
            return false;
        }

        if (
            DateTimeOffset.TryParse(
                value.Trim(),
                CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal,
                out var parsed
            )
        )
        {
            unixSeconds = parsed.ToUnixTimeSeconds();
            return true;
        }

        return false;
    }
}
