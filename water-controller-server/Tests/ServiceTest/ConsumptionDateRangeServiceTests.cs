using Infrastructure;
using Microsoft.EntityFrameworkCore;
using Model;
using Service;
using Xunit;

namespace ServiceTest;

public class ConsumptionDateRangeServiceTests : IDisposable
{
    private readonly WaterControllerDbContext _db;
    private readonly ConsumptionService _sut;

    public ConsumptionDateRangeServiceTests()
    {
        var options = new DbContextOptionsBuilder<WaterControllerDbContext>()
            .UseInMemoryDatabase(databaseName: Guid.NewGuid().ToString())
            .Options;

        _db = new WaterControllerDbContext(options);
        _sut = new ConsumptionService(_db);
    }

    public void Dispose()
    {
        _db.Dispose();
    }

    [Fact]
    public async Task GetConsumptionByDateRange_EmptyDatabase_ReturnsBucketsForWindow()
    {
        var result = await _sut.GetConsumptionByDateRange(1793491200, 1793491200 + 86400 * 7, 86400);

        Assert.Equal(0, result.TotalLiters);
        Assert.Equal(7, result.Buckets.Count);
        Assert.Equal(1793491200, result.Buckets[0].From.ToUnixTimeSeconds());
        Assert.Equal(1793491200 + 86400, result.Buckets[0].To.ToUnixTimeSeconds());
    }

    [Fact]
    public async Task GetConsumptionByDateRange_MeasurementInsideWindow_IsBucketedAndSummed()
    {
        var start = 1793491200; // 2026-11-01T00:00:00Z
        // Day 0 (Nov 1): one pulse at start+1h; Day 2 (Nov 3): three pulses at start+2d+5h
        _db.Measurements.AddRange(
            new Measurement("device-1", 10, Device.PulsesPerLiter, start + 3600),
            new Measurement("device-1", 10, Device.PulsesPerLiter * 2, start + 86400 * 2 + 5 * 3600)
        );
        await _db.SaveChangesAsync();

        var result = await _sut.GetConsumptionByDateRange(start, start + 86400 * 7, 86400);

        Assert.Equal(7, result.Buckets.Count);
        Assert.Equal(1.0, result.Buckets[0].Liters, 2);
        Assert.Equal(2.0, result.Buckets[2].Liters, 2);
        Assert.Equal(3.0, result.TotalLiters, 2);
    }

    [Fact]
    public async Task GetConsumptionByDateRange_StartInclusiveEndExclusive()
    {
        var start = 1793491200;
        _db.Measurements.AddRange(
            new Measurement("device-1", 10, Device.PulsesPerLiter, start),         // included (start)
            new Measurement("device-1", 10, Device.PulsesPerLiter * 2, start + 86400) // excluded (end)
        );
        await _db.SaveChangesAsync();

        var result = await _sut.GetConsumptionByDateRange(start, start + 86400, 3600);

        Assert.Equal(1.0, result.TotalLiters, 2);
    }

    [Fact]
    public async Task GetConsumptionByDateRange_DeviceFilter_OnlyReturnsMatchingDevice()
    {
        var start = 1793491200;
        _db.Measurements.AddRange(
            new Measurement("device-1", 10, Device.PulsesPerLiter, start + 60),
            new Measurement("device-2", 10, Device.PulsesPerLiter * 3, start + 60)
        );
        await _db.SaveChangesAsync();

        var result = await _sut.GetConsumptionByDateRange(start, start + 86400, 3600, "device-1");

        Assert.Equal(1.0, result.TotalLiters, 2);
    }

    [Fact]
    public async Task GetConsumptionByDateRange_RangeInThePast_ReturnsZero()
    {
        var start = 1793491200 - 86400 * 30;
        var measurement = new Measurement("device-1", 10, 5, DateTimeOffset.UtcNow.ToUnixTimeSeconds());
        _db.Measurements.Add(measurement);
        await _db.SaveChangesAsync();

        var result = await _sut.GetConsumptionByDateRange(start, start + 86400 * 7, 86400);

        Assert.Equal(0, result.TotalLiters);
    }

    [Fact]
    public async Task GetConsumptionByDateRange_EndBeforeStart_Throws()
    {
        await Assert.ThrowsAsync<ArgumentException>(
            () => _sut.GetConsumptionByDateRange(1000, 500, 60)
        );
    }
}
