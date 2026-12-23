using Api;
using Microsoft.AspNetCore.Mvc;
using NSubstitute;
using Service;
using Xunit;

namespace ApiTest;

public class ConsumptionDateRangeTests
{
    private readonly IConsumptionService _service = Substitute.For<IConsumptionService>();
    private readonly ConsumptionController _sut;

    public ConsumptionDateRangeTests()
    {
        _sut = new ConsumptionController(_service);
    }

    [Fact]
    public async Task Get_WithFromAndTo_CallsServiceWithUnixSeconds()
    {
        var expected = new ConsumptionOutputDto(12.5, []);
        _service
            .GetConsumptionByDateRange(1793491200, 1794096000, 86400, null)
            .Returns(expected);

        var result = await _sut.Get(null, "1d", null, null, "2026-11-01", "2026-11-08");

        var ok = Assert.IsType<OkObjectResult>(result.Result);
        Assert.Equal(expected, ok.Value);
        await _service
            .Received(1)
            .GetConsumptionByDateRange(1793491200, 1794096000, 86400, null);
    }

    [Fact]
    public async Task Get_WithDateTimeAndOffset_ParsesToUtcInstants()
    {
        _service
            .GetConsumptionByDateRange(Arg.Any<long>(), Arg.Any<long>(), Arg.Any<long>(), Arg.Any<string?>())
            .Returns(new ConsumptionOutputDto(0, []));

        await _sut.Get(null, "1h", null, null, "2026-11-01T00:00:00-05:00", "2026-11-01T12:00:00-05:00");

        // 2026-11-01T00:00-05:00 == 2026-11-01T05:00Z
        await _service
            .Received(1)
            .GetConsumptionByDateRange(1793509200, 1793552400, 3600, null);
    }

    [Fact]
    public async Task Get_WithRangeAndFrom_ReturnsBadRequest()
    {
        var result = await _sut.Get("7d", "1d", null, null, "2026-11-01", null);

        var badRequest = Assert.IsType<BadRequestObjectResult>(result.Result);
        Assert.Contains("either 'range' or 'from'", badRequest.Value!.ToString());
    }

    [Fact]
    public async Task Get_WithToButNoFrom_ReturnsBadRequest()
    {
        var result = await _sut.Get(null, "1d", null, null, null, "2026-11-08");

        var badRequest = Assert.IsType<BadRequestObjectResult>(result.Result);
        Assert.Contains("'from' is required", badRequest.Value!.ToString());
    }

    [Fact]
    public async Task Get_WithInvalidFrom_ReturnsBadRequest()
    {
        var result = await _sut.Get(null, "1d", null, null, "not-a-date", null);

        var badRequest = Assert.IsType<BadRequestObjectResult>(result.Result);
        Assert.Contains("'from' is required", badRequest.Value!.ToString());
    }

    [Fact]
    public async Task Get_WithToBeforeFrom_ReturnsBadRequest()
    {
        var result = await _sut.Get(null, "1d", null, null, "2026-11-08", "2026-11-01");

        var badRequest = Assert.IsType<BadRequestObjectResult>(result.Result);
        Assert.Contains("'to' must be after 'from'", badRequest.Value!.ToString());
    }

    [Fact]
    public async Task Get_IntervalLargerThanDateRange_ReturnsBadRequest()
    {
        var result = await _sut.Get(null, "30d", null, null, "2026-11-01", "2026-11-08");

        var badRequest = Assert.IsType<BadRequestObjectResult>(result.Result);
        Assert.Contains("Interval cannot be larger", badRequest.Value!.ToString());
    }

    [Fact]
    public async Task Get_WithToOmitted_DefaultsToNow()
    {
        _service
            .GetConsumptionByDateRange(Arg.Any<long>(), Arg.Any<long>(), Arg.Any<long>(), Arg.Any<string?>())
            .Returns(new ConsumptionOutputDto(0, []));

        await _sut.Get(null, "1d", null, null, "2026-11-01", null);

        await _service
            .Received(1)
            .GetConsumptionByDateRange(
                1793491200,
                Arg.Is<long>(end => end > 1793491200),
                86400,
                null
            );
    }

    [Fact]
    public async Task Get_WithDeviceId_TrimsAndPassesToService()
    {
        _service
            .GetConsumptionByDateRange(Arg.Any<long>(), Arg.Any<long>(), Arg.Any<long>(), Arg.Any<string?>())
            .Returns(new ConsumptionOutputDto(0, []));

        await _sut.Get(null, "1d", "  device-1  ", null, "2026-11-01", "2026-11-08");

        await _service
            .Received(1)
            .GetConsumptionByDateRange(1793491200, 1794096000, 86400, "device-1");
    }
}
