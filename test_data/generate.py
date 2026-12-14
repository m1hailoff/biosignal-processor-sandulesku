from math import sin, pi, exp
from pathlib import Path

def sample(t):
    x = .12*sin(2*pi*.25*t)+.045*sin(2*pi*50*t)+.009*sin(2*pi*17*t)
    for i in range(12):
        r = .6+.8*i
        for offset,amp,width in [(-.18,.12,.028),(-.04,-.16,.011),(0,1.1,.012),
                                 (.04,-.25,.012),(.26,.34,.055)]:
            x += amp*exp(-.5*((t-r-offset)/width)**2)
    return x

if __name__ == '__main__':
    Path(__file__).with_name('raw_signal.txt').write_text(
        ''.join(f'{sample(i/250):.8f}\n' for i in range(2500)),encoding='utf8')

