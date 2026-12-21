"""Small encoder-decoder Transformer. Both embeddings and all attention blocks start randomly."""

import math
import torch
from torch import nn
from torch.nn.utils.rnn import pad_sequence


class Translator(nn.Module):
    def __init__(self, src_size, tgt_size, width=96, depth=2):
        super().__init__()
        self.source = nn.Embedding(src_size, width, padding_idx=0)
        self.target = nn.Embedding(tgt_size, width, padding_idx=0)
        self.net = nn.Transformer(
            d_model=width,
            nhead=4,
            num_encoder_layers=depth,
            num_decoder_layers=depth,
            dim_feedforward=width * 3,
            dropout=0.1,
            batch_first=True,
        )
        self.readout = nn.Linear(width, tgt_size)
        self.readout.weight = self.target.weight
        for e in [self.source, self.target]:
            nn.init.normal_(e.weight, 0, width**-0.5)
        phase = torch.arange(512)[:, None] * torch.exp(
            torch.arange(0, width, 2) * (-math.log(10000) / width)
        )
        self.register_buffer(
            "pos", torch.stack([phase.sin(), phase.cos()], -1).flatten(1)
        )
        self.register_buffer("mask", torch.ones(512, 512, dtype=torch.bool).triu(1))

    def embed(self, x, table):
        return table(x) * math.sqrt(table.embedding_dim) + self.pos[: x.shape[1]]

    def encode(self, x):
        return self.net.encoder(
            self.embed(x, self.source), src_key_padding_mask=x.eq(0)
        )

    def decode(self, y, memory, pad):
        h = self.net.decoder(
            self.embed(y, self.target),
            memory,
            tgt_mask=self.mask[: y.size(1), : y.size(1)],
            memory_key_padding_mask=pad,
        )
        return self.readout(h)

    def forward(self, x, y):
        return self.decode(y, self.encode(x), x.eq(0))

    @torch.inference_mode()
    def generate(self, x, limit=80):
        memory = self.encode(x)
        y = torch.ones(x.shape[0], 1, dtype=torch.long)
        done = torch.zeros(x.shape[0], dtype=torch.bool)
        scores = []
        for _ in range(limit):
            logits = self.decode(y, memory, x.eq(0))[:, -1]
            logp, word = torch.log_softmax(logits, -1).max(-1)
            scores.append(logp.masked_fill(done, 0))
            y = torch.cat((y, word.masked_fill(done, 0)[:, None]), 1)
            done |= word == 2
            if done.all():
                break
        return y[:, 1:], (torch.stack(scores).sum(0) / y[:, 1:].ne(0).sum(1)).exp()


def batch(rows):
    return pad_sequence([torch.tensor(r) for r in rows], batch_first=True)
