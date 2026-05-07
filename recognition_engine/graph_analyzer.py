import networkx as nx
from typing import Dict, List, Tuple
from collections import defaultdict

from .models import Employee, RecognitionRecord, NetworkMetrics


class GraphAnalyzer:
    """Analyze recognition patterns using graph theory."""

    def __init__(self):
        self.graph = nx.DiGraph()
        self.metrics: Dict[str, NetworkMetrics] = {}

    def build_graph(self, employees: Dict[str, Employee], recognitions: List[RecognitionRecord]):
        """Build a directed graph of recognition flows."""
        # Add nodes
        for emp_id, employee in employees.items():
            self.graph.add_node(emp_id, name=employee.name, team=employee.team)

        # Add edges (recognition flows)
        for rec in recognitions:
            weight = self.graph[rec.sender_id].get(rec.receiver_id, {}).get("weight", 0) if self.graph.has_edge(rec.sender_id, rec.receiver_id) else 0
            self.graph.add_edge(rec.sender_id, rec.receiver_id, weight=weight + 1, type=rec.recognition_type)

    def calculate_metrics(self, employees: Dict[str, Employee]) -> Dict[str, NetworkMetrics]:
        """Calculate network metrics for each employee."""
        metrics = {}

        # Basic centrality measures
        in_degree = dict(self.graph.in_degree())
        out_degree = dict(self.graph.out_degree())
        betweenness = nx.betweenness_centrality(self.graph)
        closeness = nx.closeness_centrality(self.graph)
        degree_cent = nx.degree_centrality(self.graph)

        for emp_id, employee in employees.items():
            m = NetworkMetrics()

            # Inbound and outbound counts
            m.inbound_count = in_degree.get(emp_id, 0)
            m.outbound_count = out_degree.get(emp_id, 0)

            # Count unique recognizers and recipients
            predecessors = list(self.graph.predecessors(emp_id))
            successors = list(self.graph.successors(emp_id))
            m.unique_recognizers = len(predecessors)
            m.unique_recipients = len(successors)

            # Centrality measures
            m.betweenness_centrality = betweenness.get(emp_id, 0.0)
            m.closeness_centrality = closeness.get(emp_id, 0.0) if closeness.get(emp_id) is not None else 0.0
            m.degree_centrality = degree_cent.get(emp_id, 0.0)

            # Extract teams from outbound recognitions
            teams_set = set()
            for rec in employee.recognitions_given:
                if rec.team_receiver:
                    teams_set.add(rec.team_receiver)
            m.teams_recognized = list(teams_set)

            metrics[emp_id] = m

        self.metrics = metrics
        return metrics

    def identify_central_contributors(self, top_n: int = 10) -> List[Tuple[str, NetworkMetrics]]:
        """Identify employees with high inbound recognition."""
        ranked = sorted(self.metrics.items(), key=lambda x: x[1].inbound_count, reverse=True)
        return ranked[:top_n]

    def identify_silent_contributors(self, top_n: int = 10) -> List[Tuple[str, NetworkMetrics]]:
        """Identify employees with high network importance but low visibility."""
        # Combine betweenness and degree centrality, but penalize for low inbound recognition
        scored = []
        for emp_id, m in self.metrics.items():
            if m.inbound_count < 5:  # Threshold: under-recognized
                # Score based on bridging potential
                bridge_score = m.betweenness_centrality + m.degree_centrality
                scored.append((emp_id, bridge_score, m))

        ranked = sorted(scored, key=lambda x: x[1], reverse=True)
        return [(emp_id, m) for emp_id, _, m in ranked[:top_n]]

    def identify_connectors(self, top_n: int = 10) -> List[Tuple[str, NetworkMetrics, int]]:
        """Identify employees who bridge teams through recognition."""
        scored = []
        for emp_id, metrics in self.metrics.items():
            # Count recognitions across teams
            cross_team_recognitions = 0
            single_emp = None
            for emp in self.graph.nodes():
                node_data = self.graph.nodes[emp]
                if node_data.get("team") != node_data.get("team"):
                    cross_team_recognitions += 1

            # Better: use actual recognition data
            unique_teams = len(metrics.teams_recognized)
            if unique_teams > 1:
                scored.append((emp_id, metrics, unique_teams))

        ranked = sorted(scored, key=lambda x: x[2], reverse=True)
        return ranked[:top_n]

    def identify_clusters(self) -> List[List[str]]:
        """Identify teams or clusters of employees with strong internal recognition."""
        # Convert to undirected for community detection
        undirected = self.graph.to_undirected()
        communities = list(nx.community.greedy_modularity_communities(undirected))
        return [list(community) for community in communities]

    def get_recognition_flow_strength(self, sender_id: str, receiver_id: str) -> int:
        """Get the weight of recognition between two employees."""
        if self.graph.has_edge(sender_id, receiver_id):
            return self.graph[sender_id][receiver_id]["weight"]
        return 0

    def get_network_density(self) -> float:
        """Calculate overall network density."""
        if len(self.graph.nodes()) < 2:
            return 0.0
        return nx.density(self.graph)

    def get_average_recognition_distance(self) -> float:
        """Calculate average shortest path length (network distance)."""
        if not nx.is_strongly_connected(self.graph):
            # For disconnected graphs, use weakly connected version
            if nx.is_weakly_connected(self.graph):
                undirected = self.graph.to_undirected()
                return nx.average_shortest_path_length(undirected)
            return 0.0
        return nx.average_shortest_path_length(self.graph)

    def get_mutual_recognition_pairs(self) -> List[Tuple[str, str, int]]:
        """Find pairs of employees who recognize each other."""
        pairs = []
        for u in self.graph.nodes():
            for v in self.graph.successors(u):
                if self.graph.has_edge(v, u):
                    pairs.append((u, v, self.graph[u][v]["weight"] + self.graph[v][u]["weight"]))
        # Remove duplicates
        unique_pairs = []
        seen = set()
        for u, v, weight in pairs:
            if (min(u, v), max(u, v)) not in seen:
                unique_pairs.append((u, v, weight))
                seen.add((min(u, v), max(u, v)))
        return sorted(unique_pairs, key=lambda x: x[2], reverse=True)
