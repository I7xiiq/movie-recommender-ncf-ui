import torch
import torch.nn as nn


def resolve_device():
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


class NeuMF(nn.Module):
    def __init__(self, num_users, num_items, mf_dim=32, mlp_dims=(64, 32, 16), dropout=0.2):
        super().__init__()
        self.num_users = int(num_users)
        self.num_items = int(num_items)
        self.mf_dim = int(mf_dim)
        self.mlp_dims = tuple(int(d) for d in mlp_dims)

        # GMF embeddings
        self.user_gmf_emb = nn.Embedding(self.num_users, self.mf_dim)
        self.item_gmf_emb = nn.Embedding(self.num_items, self.mf_dim)

        # MLP embeddings
        mlp_init_dim = self.mlp_dims[0] // 2 if self.mlp_dims else self.mf_dim
        self.user_mlp_emb = nn.Embedding(self.num_users, mlp_init_dim)
        self.item_mlp_emb = nn.Embedding(self.num_items, mlp_init_dim)

        # MLP hidden layers
        layers = []
        input_dim = mlp_init_dim * 2
        for hidden_dim in self.mlp_dims[1:]:
            layers.append(nn.Linear(input_dim, hidden_dim))
            layers.append(nn.ReLU())
            if dropout and dropout > 0:
                layers.append(nn.Dropout(dropout))
            input_dim = hidden_dim
        self.mlp_layers = nn.Sequential(*layers) if layers else nn.Identity()

        # Final prediction layer
        predict_input_dim = self.mf_dim + input_dim
        self.output_layer = nn.Linear(predict_input_dim, 1)
        self.sigmoid = nn.Sigmoid()

        self._init_weights()

    def _init_weights(self):
        for emb in (self.user_gmf_emb, self.item_gmf_emb, self.user_mlp_emb, self.item_mlp_emb):
            nn.init.normal_(emb.weight, std=0.01)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    def forward(self, user_indices, item_indices):
        # GMF branch
        gmf_u = self.user_gmf_emb(user_indices)
        gmf_v = self.item_gmf_emb(item_indices)
        gmf_vector = gmf_u * gmf_v

        # MLP branch
        mlp_u = self.user_mlp_emb(user_indices)
        mlp_v = self.item_mlp_emb(item_indices)
        mlp_vector = torch.cat([mlp_u, mlp_v], dim=-1)
        mlp_vector = self.mlp_layers(mlp_vector)

        # Concatenate and predict
        neu_mf_vector = torch.cat([gmf_vector, mlp_vector], dim=-1)
        logits = self.output_layer(neu_mf_vector).squeeze(-1)
        return self.sigmoid(logits)