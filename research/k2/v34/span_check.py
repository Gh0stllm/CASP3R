"""Exercise the projection hook and EVM fallback against unmodified revm."""
from fixture34 import setup,prev,save,json

if __name__=='__main__':
    setup()
    checks=prev.controls()
    assert checks==json.loads((prev.here/'results/accelerated.json').read_text())['controls']
    save('projection',checks)
