"""AmbientBAS: an always-on (ambient) LLM operator for building automation systems.

The package couples an event-driven LLM agent with the EmuBAS emulator
(https://github.com/TensorBuildLab/Virtual-BAS). It contains

* ``streams``    - simulated human input streams (occupant messages, operator requests)
* ``salience``   - the ambient attention gate (normal-behaviour models, rule checks, alarms, grid events)
* ``tools``      - tools the LLM may call (read, trend, write with guardrails, work orders, replies)
* ``agents``     - the compared operating paradigms (no AI, rule-based, reactive copilot, ambient agent, polling)
* ``technician`` - a simulated maintenance crew that repairs faults reported in work orders
* ``metrics``    - truth-based KPIs (energy, cost, comfort, faults, complaints, compute)
* ``runner``     - lock-step episode runner
"""
__version__ = "0.1.0"
