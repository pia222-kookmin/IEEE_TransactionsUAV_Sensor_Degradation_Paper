"""Multi-Relational Academic Knowledge Graph with Multi-Hop Traversal (Phase 3.3).

Nodes: Paper, Author, Dataset, Method, Repository, Claim, Metric
Edges: cites, uses, improves, implemented_by, authored_by, makes_claim
Supports NetworkX locally with optional Neo4j connector.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import networkx as nx
from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    node_id: str
    node_type: str  # paper, author, dataset, method, repository, claim, metric
    label: str
    properties: Dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    source_id: str
    target_id: str
    relation: str  # cites, uses, improves, implemented_by, authored_by, makes_claim
    properties: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeGraphStore:
    """Multi-relational graph store supporting multi-hop academic reasoning."""

    def __init__(self, persistence_path: Optional[str] = "data/knowledge_graph.json"):
        self.persistence_path = Path(persistence_path) if persistence_path else None
        self.graph = nx.MultiDiGraph()
        self.neo4j_uri = os.getenv("NEO4J_URI")
        self._load_from_disk()

    def add_node(self, node_id: str, node_type: str, label: str, **properties) -> None:
        """Adds or updates a node in the knowledge graph."""
        self.graph.add_node(
            node_id,
            node_type=node_type,
            label=label,
            **properties,
        )

    def add_edge(self, source_id: str, target_id: str, relation: str, **properties) -> None:
        """Adds a directed relational edge between two entities."""
        self.graph.add_edge(source_id, target_id, relation=relation, **properties)

    # --- Predefined Academic Relations ---
    def link_citation(self, citing_paper_id: str, cited_paper_id: str) -> None:
        self.add_edge(citing_paper_id, cited_paper_id, relation="cites")

    def link_dataset_usage(self, paper_id: str, dataset_name: str) -> None:
        ds_id = f"dataset_{dataset_name.lower().replace(' ', '_')}"
        self.add_node(ds_id, node_type="dataset", label=dataset_name)
        self.add_edge(paper_id, ds_id, relation="uses")

    def link_method_improvement(self, new_method: str, baseline_method: str) -> None:
        m1 = f"method_{new_method.lower().replace(' ', '_')}"
        m2 = f"method_{baseline_method.lower().replace(' ', '_')}"
        self.add_node(m1, node_type="method", label=new_method)
        self.add_node(m2, node_type="method", label=baseline_method)
        self.add_edge(m1, m2, relation="improves")

    def link_repository(self, paper_id: str, github_url: str) -> None:
        repo_id = f"repo_{github_url.split('/')[-1]}"
        self.add_node(repo_id, node_type="repository", label=github_url, url=github_url)
        self.add_edge(paper_id, repo_id, relation="implemented_by")

    # --- Multi-Hop Traversal Queries ---
    def get_neighbors(self, node_id: str, relation_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns immediate neighbors and connecting relations."""
        if not self.graph.has_node(node_id):
            return []

        neighbors = []
        for _, target, edge_data in self.graph.out_edges(node_id, data=True):
            rel = edge_data.get("relation", "connected_to")
            if relation_filter and rel != relation_filter:
                continue
            target_data = self.graph.nodes[target]
            neighbors.append({
                "target_id": target,
                "relation": rel,
                "label": target_data.get("label", target),
                "node_type": target_data.get("node_type", "unknown"),
            })
        return neighbors

    def get_method_lineage(self, method_name: str, max_depth: int = 5) -> List[Dict[str, Any]]:
        """Traverses the 'improves' tree to discover historical evolution and ancestry."""
        m_id = f"method_{method_name.lower().replace(' ', '_')}"
        if not self.graph.has_node(m_id):
            # Try searching by label
            matched = [n for n, d in self.graph.nodes(data=True) if d.get("label", "").lower() == method_name.lower()]
            if matched:
                m_id = matched[0]
            else:
                return []

        lineage = []
        visited = set()
        queue = [(m_id, 0)]

        while queue:
            curr_id, depth = queue.pop(0)
            if curr_id in visited or depth >= max_depth:
                continue
            visited.add(curr_id)

            curr_data = self.graph.nodes[curr_id]
            for _, target, edge_data in self.graph.out_edges(curr_id, data=True):
                if edge_data.get("relation") == "improves":
                    target_data = self.graph.nodes[target]
                    lineage.append({
                        "improver": curr_data.get("label", curr_id),
                        "baseline": target_data.get("label", target),
                        "depth": depth + 1,
                    })
                    queue.append((target, depth + 1))

        return lineage

    def get_citation_subgraph(self, paper_id: str, depth: int = 2) -> Dict[str, Any]:
        """Extracts the citation network up to specified depth."""
        if not self.graph.has_node(paper_id):
            # Search by partial ID
            matched = [n for n in self.graph.nodes if paper_id in n]
            if matched:
                paper_id = matched[0]
            else:
                return {"nodes": [], "edges": []}

        nodes_set: Set[str] = {paper_id}
        edges_list: List[Dict[str, Any]] = []

        curr_frontier = {paper_id}
        for _ in range(depth):
            next_frontier = set()
            for n in curr_frontier:
                for _, target, edge_data in self.graph.out_edges(n, data=True):
                    if edge_data.get("relation") == "cites":
                        edges_list.append({"source": n, "target": target, "relation": "cites"})
                        nodes_set.add(target)
                        next_frontier.add(target)
            curr_frontier = next_frontier

        nodes_list = [
            {"node_id": n, "label": self.graph.nodes[n].get("label", n), "type": self.graph.nodes[n].get("node_type", "paper")}
            for n in nodes_set
        ]
        return {"nodes": nodes_list, "edges": edges_list}

    # --- Persistence ---
    def save_to_disk(self) -> None:
        if not self.persistence_path:
            return
        self.persistence_path.parent.mkdir(parents=True, exist_ok=True)
        data = nx.node_link_data(self.graph)
        self.persistence_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load_from_disk(self) -> None:
        if self.persistence_path and self.persistence_path.exists():
            try:
                data = json.loads(self.persistence_path.read_text(encoding="utf-8"))
                self.graph = nx.node_link_graph(data, directed=True, multigraph=True)
            except Exception:
                self.graph = nx.MultiDiGraph()

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "node_types": {
                t: len([n for n, d in self.graph.nodes(data=True) if d.get("node_type") == t])
                for t in {"paper", "author", "dataset", "method", "repository", "claim", "metric"}
            },
        }
