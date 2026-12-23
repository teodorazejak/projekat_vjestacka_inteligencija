"""Provjera odgovora koji stigne prije ili poslije roka, bez otvaranja prozora."""
import queue
from unittest.mock import Mock, patch
import gui
import engine
for elapsed in (4.95,5,5.01):
    app=Mock()
    app.gen=1
    app.auto=True
    app.state=engine.START
    player=Mock()
    player.replies=queue.Queue()
    player.replies.put((100+elapsed,{'potez':'a2-a3'}))
    with patch('gui.time.perf_counter',return_value=105.05):
        gui.App.poll(app,player,100,1)
    assert app.end.called == (elapsed>=5)
    assert app.play.called == (elapsed<5)
print('Provjera roka u GUI-ju OK')
