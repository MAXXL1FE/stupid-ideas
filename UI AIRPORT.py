import React, { useMemo, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { BarChart3, Users, Timer, Percent, PlayCircle } from "lucide-react";

function mulberry32(a) {
  return function () {
    let t = (a += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function sampleTriangular(rng, min, mode, max) {
  const u = rng();
  const c = (mode - min) / (max - min);
  if (u < c) {
    return min + Math.sqrt(u * (max - min) * (mode - min));
  }
  return max - Math.sqrt((1 - u) * (max - min) * (max - mode));
}

function sampleExponentialMinutes(rng, ratePerHour) {
  const ratePerMinute = ratePerHour / 60;
  const u = Math.max(rng(), 1e-12);
  return -Math.log(1 - u) / ratePerMinute;
}

function nextAvailableTime(slots) {
  let minIndex = 0;
  for (let i = 1; i < slots.length; i++) {
    if (slots[i] < slots[minIndex]) minIndex = i;
  }
  return [minIndex, slots[minIndex]];
}

function runSimulation(params) {
  const rng = mulberry32(Number(params.seed) || 1);

  const arrivals = [];
  let t = 0;
  while (t < params.simulationTimeMinutes) {
    t += sampleExponentialMinutes(rng, params.arrivalRatePerHour);
    if (t < params.simulationTimeMinutes) arrivals.push(t);
  }

  const checkinSlots = Array.from({ length: Math.max(1, params.checkinCounters) }, () => 0);
  const gateSlots = Array.from({ length: Math.max(1, params.gateAgents) }, () => 0);
  const checkoutSlots = Array.from({ length: Math.max(1, params.checkoutDesks) }, () => 0);

  let busyCheckin = 0;
  let busyGate = 0;
  let busyCheckout = 0;

  const waitTimes = [];
  const systemTimes = [];
  const departureTimes = [];
  const processed = [];
  let missedBoarding = 0;

  for (const arrivalTime of arrivals) {
    let now = arrivalTime;
    let totalWait = 0;

    if (rng() < params.pNeedsCheckin) {
      const [idx, available] = nextAvailableTime(checkinSlots);
      const start = Math.max(now, available);
      totalWait += start - now;
      const st = sampleTriangular(
        rng,
        params.checkinMin,
        params.checkinMode,
        params.checkinMax
      );
      busyCheckin += st;
      now = start + st;
      checkinSlots[idx] = now;
    }

    if (now < params.boardingOpens) now = params.boardingOpens;

    if (now > params.boardingCloses) {
      missedBoarding += 1;
      departureTimes.push(now);
      waitTimes.push(totalWait);
      systemTimes.push(now - arrivalTime);
      processed.push({ arrivalTime, departureTime: now, totalWait, status: "Missed boarding" });
      continue;
    }

    {
      const [idx, available] = nextAvailableTime(gateSlots);
      const start = Math.max(now, available);
      totalWait += start - now;
      now = start;

      if (now > params.boardingCloses) {
        missedBoarding += 1;
        departureTimes.push(now);
        waitTimes.push(totalWait);
        systemTimes.push(now - arrivalTime);
        processed.push({ arrivalTime, departureTime: now, totalWait, status: "Missed at gate" });
        continue;
      }

      const st = sampleTriangular(
        rng,
        params.boardingMin,
        params.boardingMode,
        params.boardingMax
      );
      busyGate += st;
      now += st;
      gateSlots[idx] = now;
    }

    {
      const [idx, available] = nextAvailableTime(checkoutSlots);
      const start = Math.max(now, available);
      totalWait += start - now;
      const st = sampleTriangular(
        rng,
        params.checkoutMin,
        params.checkoutMode,
        params.checkoutMax
      );
      busyCheckout += st;
      now = start + st;
      checkoutSlots[idx] = now;
    }

    departureTimes.push(now);
    waitTimes.push(totalWait);
    systemTimes.push(now - arrivalTime);
    processed.push({ arrivalTime, departureTime: now, totalWait, status: "Completed" });
  }

  const totalCustomers = arrivals.length;
  const horizon = Math.max(
    params.simulationTimeMinutes,
    params.boardingCloses + 60,
    ...departureTimes,
    1
  );

  const avg = (arr) => (arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0);

  return {
    totalCustomers,
    completedCustomers: totalCustomers - missedBoarding,
    missedBoarding,
    averageWaitingTimeMin: avg(waitTimes),
    averageSystemTimeMin: avg(systemTimes),
    averageArrivalTimeMin: avg(arrivals),
    averageDepartureTimeMin: avg(departureTimes),
    utilCheckin: params.checkinCounters ? busyCheckin / (params.checkinCounters * horizon) : 0,
    utilGate: params.gateAgents ? busyGate / (params.gateAgents * horizon) : 0,
    utilCheckout: params.checkoutDesks ? busyCheckout / (params.checkoutDesks * horizon) : 0,
    processed,
  };
}

function MetricCard({ title, value, icon: Icon, suffix = "" }) {
  return (
    <Card className="rounded-2xl shadow-sm">
      <CardContent className="p-5">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-muted-foreground">{title}</p>
            <p className="mt-2 text-2xl font-semibold">
              {value}
              {suffix}
            </p>
          </div>
          <div className="rounded-2xl bg-muted p-3">
            <Icon className="h-5 w-5" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function NumberField({ label, value, onChange, step = "any" }) {
  return (
    <div className="space-y-2">
      <Label>{label}</Label>
      <Input value={value} step={step} onChange={(e) => onChange(Number(e.target.value))} type="number" />
    </div>
  );
}

export default function AirportSimulationUI() {
  const [params, setParams] = useState({
    seed: 7,
    arrivalRatePerHour: 60,
    simulationTimeMinutes: 360,
    checkinCounters: 5,
    gateAgents: 2,
    checkoutDesks: 2,
    checkinMin: 2.5,
    checkinMode: 5.0,
    checkinMax: 10.0,
    boardingMin: 0.4,
    boardingMode: 0.8,
    boardingMax: 1.8,
    checkoutMin: 0.5,
    checkoutMode: 1.0,
    checkoutMax: 2.5,
    boardingOpens: 370,
    boardingCloses: 410,
    pNeedsCheckin: 0.7,
  });

  const [runKey, setRunKey] = useState(0);

  const results = useMemo(() => runSimulation(params), [params, runKey]);

  const update = (key, value) => setParams((p) => ({ ...p, [key]: value }));

  const utilizationData = [
    { label: "Check-in", value: results.utilCheckin },
    { label: "Gate", value: results.utilGate },
    { label: "Checkout", value: results.utilCheckout },
  ];

  const peakUtil = Math.max(...utilizationData.map((d) => d.value), 0);

  return (
    <div className="min-h-screen bg-background p-6">
      <div className="mx-auto grid max-w-7xl gap-6 lg:grid-cols-[380px_1fr]">
        <Card className="rounded-3xl shadow-sm">
          <CardHeader>
            <div className="flex items-center justify-between gap-3">
              <div>
                <CardTitle className="text-2xl">Airport Flow Simulator</CardTitle>
                <p className="mt-1 text-sm text-muted-foreground">
                  Interactive UI based on your SimPy queueing model.
                </p>
              </div>
              <Badge variant="secondary">Seeded</Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid gap-4">
              <NumberField label="Random seed" value={params.seed} onChange={(v) => update("seed", v)} step="1" />
              <NumberField label="Arrival rate per hour" value={params.arrivalRatePerHour} onChange={(v) => update("arrivalRatePerHour", v)} />
              <NumberField label="Simulation time (minutes)" value={params.simulationTimeMinutes} onChange={(v) => update("simulationTimeMinutes", v)} />
            </div>

            <Separator />

            <div className="grid grid-cols-3 gap-3">
              <NumberField label="Check-in" value={params.checkinCounters} onChange={(v) => update("checkinCounters", v)} step="1" />
              <NumberField label="Gate" value={params.gateAgents} onChange={(v) => update("gateAgents", v)} step="1" />
              <NumberField label="Checkout" value={params.checkoutDesks} onChange={(v) => update("checkoutDesks", v)} step="1" />
            </div>

            <Separator />

            <div className="space-y-4">
              <p className="text-sm font-medium">Service times: triangular(min, mode, max)</p>
              <div className="grid gap-3">
                <div className="grid grid-cols-3 gap-3">
                  <NumberField label="Check-in min" value={params.checkinMin} onChange={(v) => update("checkinMin", v)} />
                  <NumberField label="Check-in mode" value={params.checkinMode} onChange={(v) => update("checkinMode", v)} />
                  <NumberField label="Check-in max" value={params.checkinMax} onChange={(v) => update("checkinMax", v)} />
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <NumberField label="Boarding min" value={params.boardingMin} onChange={(v) => update("boardingMin", v)} />
                  <NumberField label="Boarding mode" value={params.boardingMode} onChange={(v) => update("boardingMode", v)} />
                  <NumberField label="Boarding max" value={params.boardingMax} onChange={(v) => update("boardingMax", v)} />
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <NumberField label="Checkout min" value={params.checkoutMin} onChange={(v) => update("checkoutMin", v)} />
                  <NumberField label="Checkout mode" value={params.checkoutMode} onChange={(v) => update("checkoutMode", v)} />
                  <NumberField label="Checkout max" value={params.checkoutMax} onChange={(v) => update("checkoutMax", v)} />
                </div>
              </div>
            </div>

            <Separator />

            <div className="grid grid-cols-2 gap-3">
              <NumberField label="Boarding opens (min)" value={params.boardingOpens} onChange={(v) => update("boardingOpens", v)} />
              <NumberField label="Boarding closes (min)" value={params.boardingCloses} onChange={(v) => update("boardingCloses", v)} />
            </div>

            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <Label>Probability customer needs check-in</Label>
                <Badge variant="outline">{Math.round(params.pNeedsCheckin * 100)}%</Badge>
              </div>
              <Slider
                value={[params.pNeedsCheckin * 100]}
                max={100}
                step={1}
                onValueChange={([v]) => update("pNeedsCheckin", v / 100)}
              />
            </div>

            <Button className="w-full rounded-2xl" size="lg" onClick={() => setRunKey((k) => k + 1)}>
              <PlayCircle className="mr-2 h-4 w-4" />
              Run simulation
            </Button>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <MetricCard title="Total customers" value={results.totalCustomers} icon={Users} />
            <MetricCard title="Avg waiting time" value={results.averageWaitingTimeMin.toFixed(2)} icon={Timer} suffix=" min" />
            <MetricCard title="Avg system time" value={results.averageSystemTimeMin.toFixed(2)} icon={BarChart3} suffix=" min" />
            <MetricCard title="Missed boarding" value={results.missedBoarding} icon={Percent} />
          </div>

          <Card className="rounded-3xl shadow-sm">
            <CardHeader>
              <CardTitle>Resource utilization</CardTitle>
            </CardHeader>
            <CardContent className="space-y-5">
              {utilizationData.map((item) => (
                <div key={item.label} className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span>{item.label}</span>
                    <span className="font-medium">{(item.value * 100).toFixed(1)}%</span>
                  </div>
                  <div className="h-3 overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full rounded-full bg-foreground transition-all"
                      style={{ width: `${Math.max(2, item.value * 100)}%`, opacity: peakUtil ? 0.55 + item.value / (peakUtil * 2) : 0.55 }}
                    />
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <div className="grid gap-6 xl:grid-cols-2">
            <Card className="rounded-3xl shadow-sm">
              <CardHeader>
                <CardTitle>Run summary</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="flex items-center justify-between"><span>Completed customers</span><span className="font-medium">{results.completedCustomers}</span></div>
                <div className="flex items-center justify-between"><span>Average arrival time</span><span className="font-medium">{results.averageArrivalTimeMin.toFixed(2)} min</span></div>
                <div className="flex items-center justify-between"><span>Average departure time</span><span className="font-medium">{results.averageDepartureTimeMin.toFixed(2)} min</span></div>
                <div className="flex items-center justify-between"><span>Check-in utilization</span><span className="font-medium">{results.utilCheckin.toFixed(3)}</span></div>
                <div className="flex items-center justify-between"><span>Gate utilization</span><span className="font-medium">{results.utilGate.toFixed(3)}</span></div>
                <div className="flex items-center justify-between"><span>Checkout utilization</span><span className="font-medium">{results.utilCheckout.toFixed(3)}</span></div>
              </CardContent>
            </Card>

            <Card className="rounded-3xl shadow-sm">
              <CardHeader>
                <CardTitle>Model notes</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-muted-foreground">
                <p>This browser UI reproduces the queueing logic of your Python model with a deterministic seeded RNG.</p>
                <p>Customers may need check-in, wait for boarding to open, queue at the gate, then pass checkout.</p>
                <p>Anyone reaching the gate after the boarding close time is counted as missed boarding and exits the system.</p>
              </CardContent>
            </Card>
          </div>

          <Card className="rounded-3xl shadow-sm">
            <CardHeader>
              <CardTitle>Sample customers</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="min-w-full text-sm">
                  <thead>
                    <tr className="border-b text-left text-muted-foreground">
                      <th className="px-3 py-2 font-medium">#</th>
                      <th className="px-3 py-2 font-medium">Arrival</th>
                      <th className="px-3 py-2 font-medium">Departure</th>
                      <th className="px-3 py-2 font-medium">Wait</th>
                      <th className="px-3 py-2 font-medium">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {results.processed.slice(0, 12).map((row, i) => (
                      <tr key={i} className="border-b last:border-0">
                        <td className="px-3 py-2">{i + 1}</td>
                        <td className="px-3 py-2">{row.arrivalTime.toFixed(2)}</td>
                        <td className="px-3 py-2">{row.departureTime.toFixed(2)}</td>
                        <td className="px-3 py-2">{row.totalWait.toFixed(2)}</td>
                        <td className="px-3 py-2">
                          <Badge variant={row.status === "Completed" ? "default" : "secondary"}>{row.status}</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
