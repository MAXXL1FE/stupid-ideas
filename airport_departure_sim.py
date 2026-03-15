import random
import simpy

# -----------------------------
# Parameters (edit these)
# -----------------------------
SEED = 7

arrival_rate_per_hour = 60.0        # customers/hour
simulation_time_minutes = 6 * 60    # minutes arrivals occur

# servers
checkin_counters = 5
gate_agents = 2
checkout_desks = 2

# service times (minutes) triangular(min, mode, max)
checkin_min, checkin_mode, checkin_max = 2.5, 5.0, 10.0
boarding_min, boarding_mode, boarding_max = 0.4, 0.8, 1.8
checkout_min, checkout_mode, checkout_max = 0.5, 1.0, 2.5

# boarding window (minutes from time 0)
boarding_opens = 6 * 60 + 10
boarding_closes = 6 * 60 + 50

# probability customer needs check-in
p_needs_checkin = 0.70


# -----------------------------
# Metrics
# -----------------------------
wait_times = []        # total queue waiting time per customer (minutes)
system_times = []      # total time in system per customer (minutes)
arrival_times = []     # customer arrival timestamps (minutes)
departure_times = []   # customer departure timestamps (minutes)
total_customers = 0

# busy time accumulators (minutes)
busy_checkin = 0.0
busy_gate = 0.0
busy_checkout = 0.0


def tri(a, mode, c):
    return random.triangular(a, c, mode)

def interarrival_minutes(rate_per_hour):
    rate_per_min = rate_per_hour / 60.0
    return random.expovariate(rate_per_min)


def customer(env, checkin, gate, checkout):
    global total_customers, busy_checkin, busy_gate, busy_checkout

    total_customers += 1

    t_arrive = env.now
    arrival_times.append(t_arrive)

    total_wait = 0.0

    # optional check-in
    if random.random() < p_needs_checkin:
        with checkin.request() as req:
            q0 = env.now
            yield req
            total_wait += env.now - q0

            st = tri(checkin_min, checkin_mode, checkin_max)
            busy_checkin += st
            yield env.timeout(st)

    # wait until boarding opens (not queue wait)
    if env.now < boarding_opens:
        yield env.timeout(boarding_opens - env.now)

    # if boarding already closed, customer leaves system here
    if env.now > boarding_closes:
        t_depart = env.now
        departure_times.append(t_depart)

        wait_times.append(total_wait)
        system_times.append(t_depart - t_arrive)
        return

    # boarding queue
    with gate.request() as req:
        q0 = env.now
        yield req
        total_wait += env.now - q0

        # if boarding closes while waiting, leave system here
        if env.now > boarding_closes:
            t_depart = env.now
            departure_times.append(t_depart)

            wait_times.append(total_wait)
            system_times.append(t_depart - t_arrive)
            return

        st = tri(boarding_min, boarding_mode, boarding_max)
        busy_gate += st
        yield env.timeout(st)

    # checkout (exit) queue
    with checkout.request() as req:
        q0 = env.now
        yield req
        total_wait += env.now - q0

        st = tri(checkout_min, checkout_mode, checkout_max)
        busy_checkout += st
        yield env.timeout(st)

    t_depart = env.now
    departure_times.append(t_depart)

    wait_times.append(total_wait)
    system_times.append(t_depart - t_arrive)


def generator(env, checkin, gate, checkout):
    while env.now < simulation_time_minutes:
        yield env.timeout(interarrival_minutes(arrival_rate_per_hour))
        env.process(customer(env, checkin, gate, checkout))


def main():
    random.seed(SEED)

    env = simpy.Environment()
    checkin = simpy.Resource(env, capacity=checkin_counters)
    gate = simpy.Resource(env, capacity=gate_agents)
    checkout = simpy.Resource(env, capacity=checkout_desks)

    env.process(generator(env, checkin, gate, checkout))

    # run long enough for system to drain after boarding closes
    horizon = max(simulation_time_minutes, boarding_closes + 60)
    env.run(until=horizon)

    avg_wait_min = (sum(wait_times) / len(wait_times)) if wait_times else 0.0
    avg_system_min = (sum(system_times) / len(system_times)) if system_times else 0.0
    avg_arrival_time_min = (sum(arrival_times) / len(arrival_times)) if arrival_times else 0.0
    avg_departure_time_min = (sum(departure_times) / len(departure_times)) if departure_times else 0.0

    # utilization (0 to 1)
    util_checkin = busy_checkin / (checkin_counters * horizon) if checkin_counters else 0.0
    util_gate = busy_gate / (gate_agents * horizon) if gate_agents else 0.0
    util_checkout = busy_checkout / (checkout_desks * horizon) if checkout_desks else 0.0

    print("total_customers:", total_customers)
    print("average_waiting_time_min:", round(avg_wait_min, 3))
    print("average_system_time_min:", round(avg_system_min, 3))
    print("average_arrival_time_min:", round(avg_arrival_time_min, 3))
    print("average_departure_time_min:", round(avg_departure_time_min, 3))
    print("util_checkin:", round(util_checkin, 3))
    print("util_gate:", round(util_gate, 3))
    print("util_checkout:", round(util_checkout, 3))


if __name__ == "__main__":
    main()