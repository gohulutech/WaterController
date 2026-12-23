using Api;
using Xunit;

namespace ApiTest;

public class DateRangeParserTests
{
    [Theory]
    [InlineData("2026-11-01", 1793491200)]
    [InlineData("2026-11-01T00:00:00Z", 1793491200)]
    [InlineData("2026-11-01T00:00:00", 1793491200)]
    [InlineData(" 2026-11-01 ", 1793491200)]
    [InlineData("2026-11-01T00:00:00-05:00", 1793509200)]
    [InlineData("2026-11-01T05:00:00+00:00", 1793509200)]
    public void TryParseUtc_ValidInput_ReturnsUnixSeconds(string input, long expected)
    {
        var ok = DateRangeParser.TryParseUtc(input, out var seconds);

        Assert.True(ok);
        Assert.Equal(expected, seconds);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData("not-a-date")]
    [InlineData("2026-13-45")]
    public void TryParseUtc_InvalidInput_ReturnsFalse(string? input)
    {
        Assert.False(DateRangeParser.TryParseUtc(input, out _));
    }
}
