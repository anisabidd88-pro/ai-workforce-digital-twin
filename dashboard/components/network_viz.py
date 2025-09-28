import streamlit as st
import plotly.graph_objects as go
import networkx as nx
import numpy as np
from typing import Dict, List

class NetworkVisualization:
    def __init__(self, dashboard):
        self.dashboard = dashboard
    
    def render_network_graph(self, network_data: Dict):
        """Render interactive network visualization"""
        st.markdown("### 🌐 Organizational Network")
        
        # Create sample network (would use real data from API)
        G = self._create_sample_network(network_data)
        
        # Network metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Nodes", len(G.nodes()))
        with col2:
            st.metric("Edges", len(G.edges()))
        with col3:
            st.metric("Density", f"{nx.density(G):.3f}")
        with col4:
            st.metric("Avg Clustering", f"{nx.average_clustering(G):.3f}")
        
        # Visualization type selector
        viz_type = st.selectbox(
            "Visualization Type",
            ["Force-Directed", "Circular", "Kamada-Kawai", "Community Structure"]
        )
        
        # Create plotly figure
        fig = self._create_network_plot(G, viz_type)
        st.plotly_chart(fig, use_container_width=True)
        
        # Node details
        st.markdown("### 🔍 Node Details")
        selected_node = st.selectbox("Select Node", list(G.nodes())[:10])
        
        if selected_node:
            node_data = G.nodes[selected_node]
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Node Properties:**")
                for key, value in node_data.items():
                    st.write(f"- {key}: {value}")
            
            with col2:
                st.write("**Connections:**")
                neighbors = list(G.neighbors(selected_node))
                st.write(f"Degree: {len(neighbors)}")
                for neighbor in neighbors[:5]:  # Show first 5 neighbors
                    st.write(f"- {neighbor}")
    
    def _create_sample_network(self, network_data: Dict):
        """Create sample network for visualization"""
        G = nx.erdos_renyi_graph(50, 0.1)  # Random graph for demo
        
        # Add node attributes based on network data
        for node in G.nodes():
            G.nodes[node]['role'] = np.random.choice(['IC', 'Manager', 'Director'])
            G.nodes[node]['department'] = np.random.choice(['Eng', 'Product', 'Sales', 'HR'])
            G.nodes[node]['influence'] = np.random.random()
            G.nodes[node]['knowledge'] = np.random.random()
        
        return G
    
    def _create_network_plot(self, G, layout_type: str):
        """Create network visualization plot"""
        # Node positions based on layout type
        if layout_type == "Force-Directed":
            pos = nx.spring_layout(G, k=1, iterations=50)
        elif layout_type == "Circular":
            pos = nx.circular_layout(G)
        elif layout_type == "Kamada-Kawai":
            pos = nx.kamada_kawai_layout(G)
        else:  # Community structure
            pos = nx.spring_layout(G, k=1, iterations=50)
        
        # Extract node positions
        node_x = []
        node_y = []
        node_text = []
        node_color = []
        node_size = []
        
        for node in G.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            node_text.append(f"Node {node}<br>Role: {G.nodes[node]['role']}<br>Influence: {G.nodes[node]['influence']:.2f}")
            node_color.append(G.nodes[node]['influence'])
            node_size.append(10 + G.nodes[node]['knowledge'] * 20)
        
        # Create edge traces
        edge_x = []
        edge_y = []
        
        for edge in G.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=0.5, color='#888'),
            hoverinfo='none',
            mode='lines'
        )
        
        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers',
            hoverinfo='text',
            text=node_text,
            marker=dict(
                showscale=True,
                colorscale='Viridis',
                color=node_color,
                size=node_size,
                colorbar=dict(
                    thickness=15,
                    title='Node Influence',
                    xanchor='left',
                    titleside='right'
                ),
                line_width=2
            )
        )
        
        fig = go.Figure(data=[edge_trace, node_trace],
                       layout=go.Layout(
                           title=f'Organizational Network - {layout_type} Layout',
                           titlefont_size=16,
                           showlegend=False,
                           hovermode='closest',
                           margin=dict(b=20,l=5,r=5,t=40),
                           annotations=[ dict(
                               text="Node size: Knowledge capital<br>Node color: Social influence",
                               showarrow=False,
                               xref="paper", yref="paper",
                               x=0.005, y=-0.002,
                               xanchor='left',
                               yanchor='bottom',
                               font=dict(size=10)
                           )],
                           xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                           yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
                       ))
        
        return fig
    
    def render_risk_analysis(self, critical_agents: List):
        """Render critical agent risk analysis"""
        st.markdown("### 🔥 Critical Risk Analysis")
        
        if not critical_agents:
            st.info("No critical agents identified")
            return
        
        # Create risk matrix
        risk_data = []
        for agent in critical_agents[:10]:  # Top 10 critical agents
            risk_data.append({
                'Agent ID': agent['agent_id'][:8],
                'Risk Score': agent['risk_score'],
                'Replacement Difficulty': agent['replacement_difficulty'],
                'Social Impact': agent['social_impact'],
                'Critical Skills': len(agent['critical_skills'])
            })
        
        df = pd.DataFrame(risk_data)
        
        # Risk scatter plot
        fig = px.scatter(
            df,
            x='Replacement Difficulty',
            y='Social Impact',
            size='Risk Score',
            color='Critical Skills',
            hover_data=['Agent ID'],
            title="Critical Agent Risk Matrix"
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Risk mitigation recommendations
        st.markdown("### 🛡️ Risk Mitigation Strategies")
        
        for agent in critical_agents[:3]:  # Top 3 most critical
            with st.expander(f"🛡️ Agent {agent['agent_id'][:8]} - Risk Score: {agent['risk_score']:.3f}"):
                st.write(f"**Critical Skills:** {', '.join(agent['critical_skills'])}")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write("**Immediate Actions:**")
                    st.write("• Initiate knowledge transfer program")
                    st.write("• Identify and train backup resources")
                    st.write("• Increase engagement and retention efforts")
                
                with col2:
                    st.write("**Long-term Strategy:**")
                    st.write("• Develop skill redundancy in team")
                    st.write("• Create detailed documentation")
                    st.write("• Implement succession planning")