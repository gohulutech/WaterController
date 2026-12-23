namespace Service;

public interface IConsumptionService
{
    Task<ConsumptionOutputDto> GetConsumption(
        long rangeSeconds,
        long intervalSeconds,
        string? deviceId = null,
        int offsetMinutes = 0
    );

    /// <summary>
    /// Consumption for the explicit window [startUnix, endUnix), bucketed by interval.
    /// </summary>
    Task<ConsumptionOutputDto> GetConsumptionByDateRange(
        long startUnix,
        long endUnix,
        long intervalSeconds,
        string? deviceId = null
    );
}
