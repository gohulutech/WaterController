using Microsoft.AspNetCore.Mvc;
using Service;

namespace Api;

[ApiController]
[Route("api/[controller]")]
public class ConsumptionController(IConsumptionService consumptionService) : ControllerBase
{
    /// <summary>
    /// Returns consumed liters over a time range, bucketed by interval.
    /// Two ways to select the range:
    ///   relative: /api/consumption?range=7d&amp;interval=1d[&amp;offsetMinutes=-300]
    ///   explicit: /api/consumption?from=2026-11-01&amp;to=2026-11-08&amp;interval=1d
    /// 'from' is inclusive and 'to' is exclusive. Dates without a timezone are treated as UTC;
    /// to cover all of Nov 1-7 pass from=2026-11-01&amp;to=2026-11-08. When 'to' is omitted it defaults to now.
    /// </summary>
    [HttpGet]
    public async Task<ActionResult<ConsumptionOutputDto>> Get(
        [FromQuery] string? range,
        [FromQuery] string interval,
        [FromQuery] string? deviceId = null,
        [FromQuery] int? offsetMinutes = null,
        [FromQuery] string? from = null,
        [FromQuery] string? to = null
    )
    {
        var normalizedDeviceId = string.IsNullOrWhiteSpace(deviceId) ? null : deviceId.Trim();

        if (!string.IsNullOrWhiteSpace(from) || !string.IsNullOrWhiteSpace(to))
        {
            return await GetByDateRange(interval, normalizedDeviceId, from, to, range);
        }

        if (!DurationParser.TryParse(range ?? "", out var rangeSeconds))
        {
            return BadRequest($"Invalid range: '{range}'. Use formats like '24h' or '7d'.");
        }

        if (!DurationParser.TryParse(interval, out var intervalSeconds))
        {
            return BadRequest($"Invalid interval: '{interval}'. Use formats like '1h' or '1d'.");
        }

        if (intervalSeconds > rangeSeconds)
        {
            return BadRequest("Interval cannot be larger than range.");
        }

        var offset = offsetMinutes ?? 0;
        return Ok(
            await consumptionService.GetConsumption(
                rangeSeconds,
                intervalSeconds,
                normalizedDeviceId,
                offset
            )
        );
    }

    private async Task<ActionResult<ConsumptionOutputDto>> GetByDateRange(
        string interval,
        string? normalizedDeviceId,
        string? from,
        string? to,
        string? range
    )
    {
        if (!string.IsNullOrWhiteSpace(range))
        {
            return BadRequest("Specify either 'range' or 'from'/'to', not both.");
        }

        if (!DurationParser.TryParse(interval, out var intervalSeconds))
        {
            return BadRequest($"Invalid interval: '{interval}'. Use formats like '1h' or '1d'.");
        }

        if (!DateRangeParser.TryParseUtc(from, out var fromUnix))
        {
            return BadRequest(
                $"'from' is required when using a date range and must be an ISO date or datetime (got '{from}')."
            );
        }

        long toUnix;
        if (string.IsNullOrWhiteSpace(to))
        {
            toUnix = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        }
        else if (!DateRangeParser.TryParseUtc(to, out toUnix))
        {
            return BadRequest(
                $"'to' must be an ISO date or datetime (got '{to}')."
            );
        }

        if (toUnix <= fromUnix)
        {
            return BadRequest("'to' must be after 'from'.");
        }

        if (intervalSeconds > toUnix - fromUnix)
        {
            return BadRequest("Interval cannot be larger than range.");
        }

        return Ok(
            await consumptionService.GetConsumptionByDateRange(
                fromUnix,
                toUnix,
                intervalSeconds,
                normalizedDeviceId
            )
        );
    }
}
