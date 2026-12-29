[Portfolio](../../README.md) / Voice exercise

# Finding a missing voice packet in 50 arrivals

**Scenario.** Two short voice samples each contain 50 arrivals. A simple row count suggests that both arrived intact. Comparing the Real-time Transport Protocol (RTP) sequence numbers shows why that conclusion is wrong.

![Synthetic RTP jitter by arrival number for baseline and impaired voice traffic](jitter.svg)

## Reproduce the comparison

```sh
python lab.py voice
```

[Baseline](baseline.csv) and [impaired](impaired.csv) contain synthetic RTP header fields for one stream each. Each row gives the 16-bit sequence number, 32-bit RTP timestamp and local arrival time in milliseconds. There is no audio or personal call data. The example uses an 8 kHz clock and 20 ms packet spacing, or 160 timestamp ticks per packet.

| Observation | Baseline | Impaired |
|---|---:|---:|
| Arrivals | 50 | 50 |
| Unique sequence numbers | 50 | 49 |
| Missing in observed range | 0 | 1 |
| Duplicate arrivals | 0 | 1 |
| Reordered unique arrivals | 0 | 1 |
| Peak smoothed jitter | 1.45 ms | 7.79 ms |
| Final smoothed jitter | 1.34 ms | 4.50 ms |

## Read the evidence

- **Rollover and reordering.** In the impaired sample, sequence `0` arrives at 362 ms and `65535` arrives at 377 ms. The counter wrapped. The older packet arrived late and closes that apparent gap.
- **Missing packet.** The sequence jumps from `8` to `10`. Packet `9` never appears. Packet `16` occurs twice. Counting distinct numbers gives one missing packet across 50 expected positions, or **2%**.
- **Timing.** Arrival gaps vary even when the source clock moves by a steady 160 ticks. The final jitter reading understates the peak in the middle of the sample.

## Method

[analyse.py](analyse.py) maps sequence numbers to signed offsets from the first packet, tracks seen offsets and counts a new offset below the current maximum as reordered. The span is the highest offset minus the lowest plus one.

For jitter, process rows in arrival order, including duplicates. Calculate the arrival interval minus the timestamp interval converted to milliseconds, calling the result `D`. Start `J` at zero and update `J = J + (abs(D) - J) / 16`. For a 36 ms arrival gap and a 20 ms timestamp gap, the first update gives 1 ms. The [tests](../../tests/test_projects.py) also cover timestamp rollover.

## What to check next

A gap at a capture point can come from the network, the sender or the capture process. Check capture drops and compare the same stream at the sender and receiver before assigning a cause. To assess playout, compare receiver buffer statistics and late discards over a longer interval.

**Limits.** Supply one continuous source per file, with fewer than half a sequence cycle between the lowest and highest extended numbers, no sender restarts and the correct clock rate. Only gaps inside the observed range are counted. The model cannot infer one-way delay, conversational quality or a production loss rate from these short traces.

[Generated results](../../RESULTS.md#voice-over-ip) · [RFC 3550, section 6.4.1 on jitter](https://www.rfc-editor.org/rfc/rfc3550.html#section-6.4.1)
