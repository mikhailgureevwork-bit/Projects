[Portfolio](../../README.md) / Optical access exercise

# Choosing a fibre split ratio over 12 km

**Design question.** A larger passive splitter serves more endpoints from one feeder. Can a 1:64 design preserve a 3 dB engineering reserve in both directions?

**Decision.** Use 1:32 for these inputs. The 1:64 downstream path has just 0.20 dB left after the reserve. Its upstream path falls 2.00 dB short. The 1:32 design leaves at least 1.00 dB after reserve in both directions.

![Spare margin after reserve. Both directions pass for 1:32. Upstream fails for 1:64.](margins.svg)

## Inputs

These values are synthetic planning assumptions. Real equipment requires the specified transmitter range, receiver limits, wavelength, splitter loss and cable measurements for that installation.

| Item | Assumed range |
|---|---|
| Fibre at 1490 nm downstream | 0.20 to 0.25 dB/km |
| Fibre at 1310 nm upstream | 0.30 to 0.35 dB/km |
| Four mated connector pairs | 0.20 to 0.50 dB per pair |
| Eight splices | 0.03 to 0.10 dB per splice |
| 1:32 splitter | 15 to 17 dB |
| 1:64 splitter | 18 to 20 dB |
| Downstream / upstream transmit power | +2 to +5 dBm / +1 to +4 dBm |
| Receiver sensitivity / overload | −27 dBm / −8 dBm |

[paths.csv](paths.csv) defines the physical paths. [optics.csv](optics.csv) defines each direction. [budget.py](budget.py) holds per-pair loss, per-splice loss and reserve. Run the calculation from the repository root.

```sh
python lab.py fibre
```

## Worked example for 1:64 upstream

| Step | Calculation | Result |
|---|---|---:|
| Maximum fibre loss | 12 km × 0.35 dB/km | 4.20 dB |
| Maximum connection and splice loss | 4 × 0.50 + 8 × 0.10 | 2.80 dB |
| Maximum total loss | 4.20 + 2.80 + 20.00 | 27.00 dB |
| Weakest received power | +1 dBm − 27 dB | −26.00 dBm |
| Margin above sensitivity | −26 − (−27) | 1.00 dB |
| Remaining after reserve | 1.00 − 3.00 | **−2.00 dB** |

The calculated signal still exceeds sensitivity. It misses the chosen reserve, so this is a design concern even though the link could initially operate.

## Why the shortest path can also fail

The strongest received power equals maximum transmitted power minus minimum loss. Subtract that from the receiver overload limit to find overload headroom. The example bench path has just 0.44 dB minimum downstream loss. At +5 dBm transmit power, the receiver could see +4.56 dBm, **12.56 dB above** its assumed limit.

A design passes this screen only when both the spare margin and overload headroom are non-negative in both directions. [All six results](../../RESULTS.md#fibre-link-budget) show the two checks independently.

**Next engineering step.** Verify the device data sheets, actual route and component losses. Check the relevant optical class, reach, reflectance and other applicable constraints before accepting a real installation. These calculations cover optical power only.

**Reference** · [Fiber Optic Association guide to calculating loss budgets](https://www.foa.org/tech/lossbudg.htm)
