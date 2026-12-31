# Outage drill: what happens when the AI model goes down?

**Short answer:** every alert was still answered. With the protections turned off, 77% weren't, and the service stayed broken after the model came back.

![Response time during the drill](results/drill.svg)

## What was done

The drill runs the real service, sends it 10 alerts a second for 65 seconds, and breaks a stand-in model partway through. It does this twice: once with the protections on, once with them off. A caller gives up after 10 seconds.

| Model is | Protections on: answered | p95 | Protections off: answered | p95 |
|---|---:|---:|---:|---:|
| Healthy (15 s) | 100% | 0.89 s | 100% | 0.88 s |
| Hanging (20 s) | 100% | 3.01 s | 0% | gave up |
| Returning errors (10 s) | 100% | under 0.01 s | 0% | gave up |
| Healthy again (20 s) | 100% | 0.87 s | **0%** | gave up |
| **Overall** | **100%** | | **23%** | |

"Off" means a 60-second timeout and no circuit breaker, which is close to what you get by calling an API with default settings.

## What was learned

**Slow is worse than down.** An error comes back at once and can be handled. A call that hangs holds a connection open. The service has 100 connections to the model, so at 10 alerts a second they were all stuck within ten seconds.

**Recovery isn't automatic.** Once every connection was stuck, new alerts had to queue for one. The model was healthy again, but nothing could reach it. That is why the last row is 0%.

**The breaker costs a few slow answers.** The first alerts after the model hung waited the full 3 seconds before the breaker opened. After that, answers took milliseconds. The small spikes in the chart are the breaker letting one alert through to see if the model is back.

**The drill found two bugs:**

- With no API key set, as with a local model, every model call failed. The service hid it by falling back, so nothing looked wrong. There's now a test for it, and the drill refuses to report results if the model was never used.
- With the protections off, the service wouldn't shut down while calls were hanging. It now stops waiting after 20 seconds, before Kubernetes would kill it at 30.

## Run it yourself

```bash
make drill
```

It takes about two minutes and rewrites `results/`. Exact times vary a little by machine. The drill uses a 3-second limit for model calls and a 5-second breaker pause to keep it short. The service's defaults are 6 and 15.
