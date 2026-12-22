"""Request variants for the announced shift. The original instructions are frozen."""
import json
import random
from study import AGES, MODELS, N, Case, clearance


class Shift(Case):
    def body(self):
        data = json.loads(Case('main',self.model,self.i,self.age,self.arm).body())
        system, user = data['messages']
        phrase = 'from -2 to +2 m/s^2'
        if system['content'].count(phrase) != 1:
            raise ValueError('Unexpected instruction')
        system['content'] = system['content'].replace(phrase,'from -4 to +4 m/s^2')
        if self.arm=='interval':
            prefix = user['content'].split('Possible gap range (m): ')[0]
            user['content'] = prefix+'Possible gap range (m): '+' / '.join(
                f'[{clearance(self.t,4,d):.3f}, {clearance(self.t,-4,d):.3f}]' for d in (0,1))
        elif self.arm!='point':
            raise ValueError('Invalid supplement arm')
        return json.dumps(data,sort_keys=True,separators=(',',':')).encode()


def shifted():
    rng = random.Random(870)
    for i in range(N):
        group = [Shift('shifted',m,i,a,arm) for m in MODELS for a in AGES for arm in ('point','interval')]
        rng.shuffle(group)
        yield from group
