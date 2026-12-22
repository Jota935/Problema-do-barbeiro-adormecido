"""
Domínio de estados - Problema do Barbeiro Adormecido

Regras de primeira parte:
  - configuração da barbearia (nº de cadeiras, tempos de corte)
  - estados do barbeiro e dos clientes (e transições permitidas)
  - sala de espera (fila com capacidade limitada)
  - a barbearia (junta barbeiro + sala + cliente em atendimento)

"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from enum import Enum, auto
from itertools import count
from typing import Deque, Optional


# ---------------------------------------------------------------- Estados
class EstadoBarbeiro(Enum):
    A_DORMIR = auto()
    A_CORTAR = auto()


class EstadoCliente(Enum):
    CHEGOU = auto()         
    A_ESPERAR = auto()       
    A_SER_ATENDIDO = auto()  
    ATENDIDO = auto()       
    DESISTIU = auto()        


# Transições válidas: estado atual -> estados possíveis a seguir
TRANSICOES_BARBEIRO = {
    EstadoBarbeiro.A_DORMIR: {EstadoBarbeiro.A_CORTAR},

    EstadoBarbeiro.A_CORTAR: {EstadoBarbeiro.A_DORMIR, EstadoBarbeiro.A_CORTAR},
}

TRANSICOES_CLIENTE = {
    EstadoCliente.CHEGOU: {
        EstadoCliente.A_SER_ATENDIDO,  
        EstadoCliente.A_ESPERAR,       
        EstadoCliente.DESISTIU,        
    },
    EstadoCliente.A_ESPERAR: {EstadoCliente.A_SER_ATENDIDO},
    EstadoCliente.A_SER_ATENDIDO: {EstadoCliente.ATENDIDO},
    EstadoCliente.ATENDIDO: set(),
    EstadoCliente.DESISTIU: set(),
}


# ---------------------------------------------------------- Configuração
@dataclass(frozen=True)
class ConfigBarbearia:
    """Regras da barbearia (imutáveis depois de criadas)."""
    num_cadeiras: int = 3            # cadeiras na sala de espera
    tempo_corte_min: float = 1.0     # segundos
    tempo_corte_max: float = 3.0

    def __post_init__(self) -> None:
        if self.num_cadeiras < 1:
            raise ValueError("A sala de espera precisa de pelo menos 1 cadeira.")
        if not 0 < self.tempo_corte_min <= self.tempo_corte_max:
            raise ValueError("Tempos de corte inválidos.")


# --------------------------------------------------------------- Cliente
_gerador_ids = count(1)


@dataclass
class Cliente:
    id: int = field(default_factory=lambda: next(_gerador_ids))
    estado: EstadoCliente = EstadoCliente.CHEGOU
    hora_chegada: float = field(default_factory=time.time)

    def mudar_estado(self, novo: EstadoCliente) -> None:
        if novo not in TRANSICOES_CLIENTE[self.estado]:
            raise ValueError(
                f"Cliente {self.id}: transição inválida "
                f"{self.estado.name} -> {novo.name}"
            )
        self.estado = novo

    def __str__(self) -> str:
        return f"Cliente {self.id} [{self.estado.name}]"


# ---------------------------------------------------------- Sala de espera
class SalaEspera:
    """Fila FIFO com número limitado de cadeiras."""

    def __init__(self, capacidade: int) -> None:
        self.capacidade = capacidade
        self._fila: Deque[Cliente] = deque()

    @property
    def ocupadas(self) -> int:
        return len(self._fila)

    @property
    def livres(self) -> int:
        return self.capacidade - self.ocupadas

    @property
    def cheia(self) -> bool:
        return self.ocupadas >= self.capacidade

    @property
    def vazia(self) -> bool:
        return not self._fila

    def sentar(self, cliente: Cliente) -> None:
        if self.cheia:
            raise RuntimeError("Sala de espera cheia.")
        cliente.mudar_estado(EstadoCliente.A_ESPERAR)
        self._fila.append(cliente)

    def proximo(self) -> Cliente:
        if self.vazia:
            raise RuntimeError("Sala de espera vazia.")
        return self._fila.popleft()


# -------------------------------------------------------------- Barbearia
class Barbearia:
    """Estado global: barbeiro + cadeira do barbeiro + sala de espera."""

    def __init__(self, config: ConfigBarbearia | None = None) -> None:
        self.config = config or ConfigBarbearia()
        self.sala = SalaEspera(self.config.num_cadeiras)
        self.estado_barbeiro = EstadoBarbeiro.A_DORMIR
        self.cliente_atual: Optional[Cliente] = None
        self.atendidos = 0
        self.desistencias = 0

    def _mudar_barbeiro(self, novo: EstadoBarbeiro) -> None:
        if novo not in TRANSICOES_BARBEIRO[self.estado_barbeiro]:
            raise ValueError(
                f"Barbeiro: transição inválida "
                f"{self.estado_barbeiro.name} -> {novo.name}"
            )
        self.estado_barbeiro = novo

    def cliente_chega(self, cliente: Cliente) -> EstadoCliente:
        """Aplica as regras quando um cliente entra. Devolve o novo estado."""
        if self.estado_barbeiro is EstadoBarbeiro.A_DORMIR:
            self._iniciar_corte(cliente)          # acorda o barbeiro
        elif not self.sala.cheia:
            self.sala.sentar(cliente)
        else:
            cliente.mudar_estado(EstadoCliente.DESISTIU)
            self.desistencias += 1
        return cliente.estado

    def terminar_corte(self) -> Optional[Cliente]:
        """Barbeiro acaba o corte: chama o próximo ou vai dormir."""
        if self.cliente_atual is None:
            raise RuntimeError("Não há nenhum corte em curso.")
        self.cliente_atual.mudar_estado(EstadoCliente.ATENDIDO)
        self.atendidos += 1
        self.cliente_atual = None

        if self.sala.vazia:
            self._mudar_barbeiro(EstadoBarbeiro.A_DORMIR)
            return None
        proximo = self.sala.proximo()
        self._iniciar_corte(proximo)
        return proximo

    def _iniciar_corte(self, cliente: Cliente) -> None:
        cliente.mudar_estado(EstadoCliente.A_SER_ATENDIDO)
        self.cliente_atual = cliente
        self._mudar_barbeiro(EstadoBarbeiro.A_CORTAR)

    def __str__(self) -> str:
        atual = self.cliente_atual.id if self.cliente_atual else "-"
        return (f"Barbeiro: {self.estado_barbeiro.name} | A cortar: {atual} | "
                f"Sala: {self.sala.ocupadas}/{self.sala.capacidade} | "
                f"Atendidos: {self.atendidos} | Desistências: {self.desistencias}")


# ------------------------------------------------------- Demonstração
if __name__ == "__main__":
    barbearia = Barbearia(ConfigBarbearia(num_cadeiras=2))
    print(barbearia)

    for _ in range(4):                       
        c = Cliente()
        barbearia.cliente_chega(c)
        print(f"{c}  ->  {barbearia}")

    while barbearia.cliente_atual:           
        barbearia.terminar_corte()
        print(barbearia)
