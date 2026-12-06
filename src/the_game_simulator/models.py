import random
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import StrEnum


class MoveType(StrEnum):
    PLAY = "PLAY"
    END_TURN = "END_TURN"


class Card(int):
    def __new__(cls, n: int):
        if n < 1:
            raise ValueError("Card number must be between 2 and 99")
        return super().__new__(cls, n)


class EmptyDeckError(Exception):
    pass


class Deck:
    def __init__(self):
        self.cards = [Card(n) for n in range(2, 100)]

    def draw(self) -> Card:
        if not self.cards:
            raise EmptyDeckError("Deck is empty")
        return self.cards.pop()

    def shuffle(self):
        random.shuffle(self.cards)

    def __repr__(self) -> str:
        return f"Deck({len(self.cards)} cards)"

    def is_empty(self) -> bool:
        return not self.cards


validation_function_type = Callable[[Card, Card], bool]


def increasing(last_card: Card, new_card: Card) -> bool:
    return new_card > last_card or new_card == last_card - 10


def decreasing(last_card: Card, new_card: Card) -> bool:
    return new_card < last_card or new_card == last_card + 10


class CardNotAllowedError(Exception):
    pass


class Stack:
    def __init__(
        self,
        validation_function: validation_function_type,
        start_card: Card,
    ):

        self.cards: list[Card] = [start_card]
        self.validation_function = validation_function

    def push(self, card: Card):
        if not self.is_card_allowed(card):
            raise CardNotAllowedError("Invalid card for this stack")
        self.cards.append(card)

    def is_card_allowed(self, card: Card) -> bool:
        return not self.cards or self.validation_function(self.cards[-1], card)

    def __repr__(self) -> str:
        return f"Stack({self.validation_function.__name__}, card={self.cards[-1]})"

    def print(self):
        print(f"Stack {self.validation_function.__name__} -  {self.cards[-1]}")


class Hand:
    def __init__(self, cards: list[Card] | None = None, max_size: int = 6):
        self.cards: list[Card] = cards or []
        self.max_size = max_size

    def add_card(self, card: Card):
        if len(self.cards) >= self.max_size:
            raise ValueError("Hand is full")
        self.cards.append(card)

    def remove_card(self, card: Card):
        self.cards.remove(card)

    def __str__(self) -> str:
        return f"Hand(cards={self.cards})"

    def is_empty(self) -> bool:
        return not self.cards

    @property
    def size(self) -> int:
        return len(self.cards)


class Player:
    def __init__(self, name: str, hand: Hand):
        self.name = name
        self.hand = hand

    def __str__(self) -> str:
        return f"{self.name.upper()} - hand: {self.hand})"

    def __repr__(self) -> str:
        return f"{self.name.upper()} - hand: {self.hand})"


@dataclass
class PlayMove:
    card: Card
    stack: Stack


class EndTurnMove:
    pass


class GameState:
    def __init__(self, players: tuple[Player, ...], deck: Deck, stacks: list[Stack]):
        self.players = players
        self.deck = deck
        self.stacks = stacks
        self.player_order = list(players)
        self.current_player_index = 0
        self.played_cards: list[Card] = []

    def __repr__(self) -> str:
        return (
            f"GameState(players={self.players}, deck={self.deck}, stacks={self.stacks})"
        )

    def __str__(self) -> str:
        return f"Players={self.players}, Deck={self.deck}, Stacks={self.stacks}"

    @property
    def current_player(self) -> Player:
        return self.player_order[self.current_player_index]

    @property
    def min_cards_per_turn(self) -> int:
        if self.deck.is_empty():
            return 1
        return 2

    def can_turn_end(self) -> bool:
        return (
            len(self.played_cards) >= self.min_cards_per_turn
        ) | self.current_player.hand.is_empty()

    def next_player(self) -> Player:
        self.current_player_index = (self.current_player_index + 1) % len(
            self.player_order
        )
        return self.current_player

    def moves_available_iter(self) -> Iterator[PlayMove]:
        for card in self.current_player.hand.cards:
            for stack in self.stacks:
                if stack.is_card_allowed(card):
                    yield PlayMove(card, stack)

    def can_player_make_move(self) -> bool:
        return any(True for _ in self.moves_available_iter())


class Turn:
    def __init__(self, game_state: GameState):
        self.game_state = game_state
        self.current_player = game_state.current_player
        self._turn_over = False

    def make_move(self, move: PlayMove | EndTurnMove):
        if isinstance(move, PlayMove):
            self.play_move(move)
        elif isinstance(move, EndTurnMove):
            self.end_turn()

    def play_move(self, move: PlayMove):
        if move.card not in self.current_player.hand.cards:
            raise ValueError("Card not in player's hand")
        try:
            move.stack.push(move.card)
        except CardNotAllowedError as e:
            raise ValueError(str(e))
        self.current_player.hand.remove_card(move.card)
        self.game_state.played_cards.append(move.card)
        print(f"{self.current_player.name} played {move.card} on {move.stack}")

    def end_turn(self):
        if not self.game_state.can_turn_end():
            raise ValueError("Not enough cards played to end turn")
        self.game_state.played_cards.clear()
        for _ in range(
            self.current_player.hand.max_size - len(self.current_player.hand.cards)
        ):
            self.current_player.hand.add_card(self.game_state.deck.draw())
        self.current_player = self.game_state.next_player()
        self._turn_over = True
        print(f"Turn ended. Next player is {self.current_player.name}")

    @property
    def turn_over(self) -> bool:
        return self._turn_over


def init_game(num_players: int = 3) -> GameState:
    deck = Deck()
    deck.shuffle()
    players = tuple(Player(f"Player{i + 1}", Hand()) for i in range(num_players))
    for player in players:
        for _ in range(6):
            player.hand.add_card(deck.draw())
    stacks = [
        Stack(increasing, Card(1)),
        Stack(increasing, Card(1)),
        Stack(decreasing, Card(100)),
        Stack(decreasing, Card(100)),
    ]
    return GameState(players, deck, stacks)


def view_game_state(game_state: GameState):
    # clear screen
    print("\033[H\033[J", end="")
    print("Players:")
    print(" - ".join(player.name for player in game_state.players))
    print(f"Deck: {game_state.deck}")
    print("Stacks:")
    for stack in game_state.stacks:
        print(f"  {stack}")
    print("Current player:")
    print(f"  {game_state.current_player.name}")
    print(f"  Hand: {game_state.current_player.hand}")


def main():
    game_state = init_game()

    game_over: bool = False
    while not game_over:
        turn = Turn(game_state)
        while not turn.turn_over:
            view_game_state(game_state)
            if turn.current_player.hand.is_empty():
                turn.end_turn()
                continue

            if not game_state.can_player_make_move():
                print(f"{turn.current_player.name} cannot make a move! Game over!")
                game_over = True
                break

            move: PlayMove | EndTurnMove = get_player_move(
                turn.current_player, game_state
            )
            turn.make_move(move)
            time.sleep(3)


def get_player_move(player: Player, game_state: GameState) -> PlayMove | EndTurnMove:
    if game_state.can_turn_end():
        return EndTurnMove()
    for move in game_state.moves_available_iter():
        return move
    raise ValueError("No valid moves available! Game should have been over!")


if __name__ == "__main__":
    main()
