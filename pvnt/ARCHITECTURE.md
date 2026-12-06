# Architecture and non-negotiable requirements

- Separate management/control plane from the data plane. Prefer existing kernel networking and encrypted transports rather than relaying every byte through an additional userspace process.
- Keep independent destination groups, extensible beyond four destinations. A fixed-region service must not silently change its exit region. A separate automatic group may select permitted destinations.
- Monitor RTT, delay variation, sampled loss, availability, queue drops and resource pressure. Distinguish probe failures from measured packet loss and distinguish host-wide utilization from process utilization.
- Preserve healthy established connections where feasible; avoid claims of seamless migration when a broken path or changed exit address invalidates existing sessions.
- Use bounded memory, incremental dashboard telemetry, limited logs, independently scheduled monitoring and explicit engine capabilities.
- Changes to network resources require ownership validation, rollback and protection of unrelated management routes. Avoid global firewall flushes and uncontrolled restart loops.
- Do not require Docker, a database or a licensing service for the lightweight controller. Keep optional engines separate.

The current preview supports TCP/mTLS integration and kernel route-control components; full encrypted kernel forwarding and external-engine operation require independent real-node validation.
