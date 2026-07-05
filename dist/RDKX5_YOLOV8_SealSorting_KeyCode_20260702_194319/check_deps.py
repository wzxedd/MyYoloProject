import importlib
import sys


RUNTIME_MODULES = ['onnxruntime', 'cv2', 'numpy']
OPTIONAL_MODULES = ['ultralytics', 'onnx', 'onnxsim']


def check_module(name, required=True):
    try:
        mod = importlib.import_module(name)
        ver = getattr(mod, '__version__', getattr(mod, 'version', 'unknown'))
        print(f'{name} OK {ver}')
        return True
    except Exception as e:
        level = 'ERROR' if required else 'OPTIONAL_MISSING'
        print(f'{name} {level} {e.__class__.__name__}: {e}')
        return not required


ok = True
for module in RUNTIME_MODULES:
    ok = check_module(module, required=True) and ok

for module in OPTIONAL_MODULES:
    check_module(module, required=False)

print('RUNTIME_OK' if ok else 'RUNTIME_MISSING')
sys.exit(0 if ok else 1)
