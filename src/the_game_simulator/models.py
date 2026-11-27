import random
import time
from collections.abc import Callable
from itertools import cycle


class Card(int):
    def __new__(cls, n: int):
        if n < 1:
            raise ValueError("Card number must be between 2 and 99")
        return super().__new__(cls, n)


class Deck:
    def __init__(self):
        self.cards = [Card(n) for n in range(2, 100)]

    def draw(self) -> Card:
        if not self.cards:
            raise ValueError("Deck is empty")
        return self.cards.pop()

    def shuffle(self):
        random.shuffle(self.cards)

    def __repr__(self) -> str:
        return f"Deck({len(self.cards)} cards)"


validation_function_type = Callable[[Card, Card], bool]


def increasing(last_card: Card, new_card: Card) -> bool:
    return new_card > last_card or new_card == last_card - 10


def decreasing(last_card: Card, new_card: Card) -> bool:
    return new_card < last_card or new_card == last_card + 10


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
            raise ValueError("Invalid card for this stack")
        self.cards.append(card)

    def is_card_allowed(self, card: Card) -> bool:
        return not self.cards or self.validation_function(self.cards[-1], card)

    def __repr__(self) -> str:
        return f"Stack({self.validation_function.__name__}, card={self.cards[-1]})"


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


class Player:
    def __init__(self, name: str, hand: Hand):
        self.name = name
        self.hand = hand

    def __str__(self) -> str:
        return f"Player(name={self.name}, hand={self.hand})"

    def __repr__(self) -> str:
        return f"Player(name={self.name}, hand={self.hand})"


class GameState:
    def __init__(self, players: tuple[Player, ...], deck: Deck, stacks: list[Stack]):
        self.players = players
        self.deck = deck
        self.stacks = stacks

    def __repr__(self) -> str:
        return (
            f"GameState(players={self.players}, deck={self.deck}, stacks={self.stacks})"
        )

    def __str__(self) -> str:
        return f"Players={self.players}, Deck={self.deck}, Stacks={self.stacks}"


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
    print("Players:")
    for player in game_state.players:
        print(f"  {player}")
    print(f"Deck: {game_state.deck}")
    print("Stacks:")
    for stack in game_state.stacks:
        print(f"  {stack}")


def main():
    game_state = init_game()
    view_game_state(game_state)

    game_over: bool = False
    for player in cycle(game_state.players):
        print(f"{player.name}'s turn")
        view_game_state(game_state)

        if not any(
            card
            for card in player.hand.cards
            if any(stack.is_card_allowed(card) for stack in game_state.stacks)
        ):
            print(f"{player.name} has no valid moves. Game over.")
            game_over = True
            break

        execute_player_move(game_state, player)

        # view stacks:
        print("Stacks after first move:")
        for stack in game_state.stacks:
            print(f"  {stack}")

        execute_player_move(game_state, player)

        while not player.hand.is_empty():
            another_move = input(
                f"{player.name}, you still have cards. Do you want to make another move? (y/n): "
            )
            if another_move.lower() != "y":
                print(f"{player.name} ends their turn.")
                break
            else:
                print(f"{player.name} continues their turn.")
                for stack in game_state.stacks:
                    print(f"  {stack}")
                execute_player_move(game_state, player)

        time.sleep(3)


def execute_player_move(game_state, player):
    card, stack = select_move(player.hand, game_state.stacks)
    stack.push(card)
    player.hand.remove_card(card)


def select_move(hand: Hand, stacks: list[Stack]) -> tuple[Card, Stack]:
    card = select_card(hand)
    stack = select_stack(stacks)
    while not stack.is_card_allowed(card):
        print("Invalid move. Try again.")
        card = select_card(hand)
        stack = select_stack(stacks)

    return card, stack


def select_card(hand: Hand) -> Card:
    for i, card in enumerate(hand.cards):
        print(f"{i + 1}: {card}")
    choice = int(input("Select a card by number: ")) - 1
    return hand.cards[choice]


def select_stack(stacks: list[Stack]) -> Stack:
    for i, stack in enumerate(stacks):
        print(f"{i + 1}: {stack}")
    choice = int(input("Select a stack by number: ")) - 1
    return stacks[choice]


if __name__ == "__main__":
    main()
