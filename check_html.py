import importlib.machinery
import importlib.util

loader = importlib.machinery.SourcelessFileLoader('_gamehub_original', 'gamehub_desktop.cpython-315.pyc')
spec = importlib.util.spec_from_loader(loader.name, loader)
gamehub = importlib.util.module_from_spec(spec)
loader.exec_module(gamehub)

print('INDEX_HTML type:', type(gamehub.INDEX_HTML))
print('INDEX_HTML length:', len(gamehub.INDEX_HTML))
print('Has xbox-loading:', 'xbox-loading' in gamehub.INDEX_HTML)
print('Has xbox-signin:', 'xbox-signin' in gamehub.INDEX_HTML)
print('Has app:', 'id="app"' in gamehub.INDEX_HTML)