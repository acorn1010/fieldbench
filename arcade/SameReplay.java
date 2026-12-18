import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.ArrayList;

import com.codingame.game.Player;
import com.codingame.game.engine.Action;
import com.codingame.game.engine.GameState;
import com.codingame.gameengine.core.SoloGameManager;

/** Score batches of generated boards using the CodinGame referee, without the display. */
public final class SameReplay {
    public static void main(String[] args) throws Exception {
        var input = new BufferedReader(new InputStreamReader(System.in));
        String header;
        while ((header = input.readLine()) != null) {
            int steps = Integer.parseInt(header);
            var match = new SoloGameManager<Player>();
            match.lines = new ArrayList<>();
            for (int row = 0; row < 15; row++) {
                match.lines.add(input.readLine());
            }
            var game = new GameState(match);
            for (int i = 0; i < steps; i++) {
                Action action = game.validate(input.readLine());
                if (action.invalid || game.terminal) {
                    throw new IllegalArgumentException("Different action validation");
                }
                game.apply(action);
            }
            System.out.println(game.score + " " + game.terminal);
        }
    }
}
