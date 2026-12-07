"""Ideal controller model: 512 issued steps per F/R, one step per 4 ms.

Counts are commanded steps, never measured shaft position. Hardware scheduling
and Serial latency may differ from this ideal model.
"""
import math

STEP_SECONDS = .004
STEPS_PER_COMMAND = 512
UINT32 = 2**32


class MotorModel:
    def __init__(self, now=0):
        self.commanded_steps = 0
        self.remaining_steps = 0
        self.direction = 'none'
        self.running = False
        self.coils = False
        self.reason = 'boot'
        self.last_step = now
        self.command_id = None

    def seed(self, telemetry, now):
        self.commanded_steps = telemetry['commanded_steps']
        self.remaining_steps = telemetry['remaining_steps']
        self.direction = telemetry['direction']
        self.running = telemetry['controller_state'] == 'stepping'
        self.coils = telemetry['coils_energized']
        self.reason = telemetry['reason']
        self.last_step = now
        self.command_id = None

    def advance(self, now):
        if not self.running:
            return
        available = max(0, math.floor((now-self.last_step)/STEP_SECONDS+1e-8))
        issued = min(available,self.remaining_steps)
        if issued:
            self.commanded_steps = (self.commanded_steps+issued) % UINT32
            self.remaining_steps -= issued
            self.last_step += issued*STEP_SECONDS
            self.coils = True
        if self.remaining_steps == 0 and now-self.last_step >= STEP_SECONDS-1e-10:
            self.running, self.coils, self.reason = False, False, 'completed'

    def command(self, command, now, request_id=None):
        if command not in ('f','r','s'):
            raise ValueError('Use f/r/s')
        self.advance(now)
        self.command_id = request_id
        if command == 's':
            self.running, self.coils, self.remaining_steps = False, False, 0
            self.reason = 'stop_command'
        else:
            self.direction = 'forward' if command == 'f' else 'reverse'
            self.remaining_steps = STEPS_PER_COMMAND
            self.running, self.reason = True, 'start_command'
            self.last_step = now

    def values(self, now):
        self.advance(now)
        return dict(controller_state='stepping' if self.running else 'idle',
            direction=self.direction,commanded_steps=self.commanded_steps,
            remaining_steps=self.remaining_steps,coils_energized=self.coils,reason=self.reason)

    def prediction(self, now):
        values = self.values(now)
        return dict(model='ideal_512_steps_4ms',command_id=self.command_id,
            expected_state=values['controller_state'],expected_direction=values['direction'],
            expected_commanded_steps=values['commanded_steps'],expected_remaining_steps=values['remaining_steps'])


def comparison(prediction, telemetry):
    if prediction is None:
        return None
    if (prediction.get('model') != 'ideal_512_steps_4ms'
            or prediction.get('expected_state') not in ('idle','stepping')
            or prediction.get('expected_direction') not in ('none','forward','reverse')):
        raise ValueError('Invalid prediction')
    for field,maximum in (('expected_commanded_steps',UINT32-1),('expected_remaining_steps',512)):
        if type(prediction.get(field)) is not int or not 0 <= prediction[field] <= maximum:
            raise ValueError('Invalid prediction counter')
    command_id=prediction.get('command_id')
    if command_id is not None:
        from mqtt_bus import valid_id
        if not valid_id(command_id):
            raise ValueError('Invalid prediction command ID')
    delta=(prediction['expected_commanded_steps']-telemetry['commanded_steps']+2**31)%UINT32-2**31
    return dict(prediction, observed_state=telemetry['controller_state'],
        observed_direction=telemetry['direction'],observed_commanded_steps=telemetry['commanded_steps'],
        observed_remaining_steps=telemetry['remaining_steps'],steps_delta=delta,
        observed_sequence=telemetry['sequence'],reference_only=True,
        status='command_reference' if command_id else 'baseline_only')
