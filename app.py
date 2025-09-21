import streamlit as st
import pandas as pd
from collections import defaultdict
from typing import Dict, List, Tuple
import math

class GroupPayApp:
    def __init__(self):
        if 'people' not in st.session_state:
            st.session_state.people = []
        if 'transactions' not in st.session_state:
            st.session_state.transactions = []
    
    def minimize_transactions(self) -> List[Tuple[str, str, float]]:
        """
        Algorithm to minimize the number of transactions using a greedy approach.
        Returns a list of (debtor, creditor, amount) tuples.
        """
        if not st.session_state.transactions:
            return []
        
        # Calculate net balance for each person
        net_balance = defaultdict(float)
        
        for transaction in st.session_state.transactions:
            payer = transaction['payer']
            amount = transaction['amount']
            participants = transaction['participants']
            
            # Amount each participant should pay
            per_person = amount / len(participants)
            
            # Add amount to payer's credit
            net_balance[payer] += amount
            
            # Subtract each participant's share from their balance
            for participant in participants:
                net_balance[participant] -= per_person
        
        # Separate creditors (positive balance) and debtors (negative balance)
        creditors = []
        debtors = []
        
        for person, balance in net_balance.items():
            if balance > 0.01:  # Small threshold to handle floating point precision
                creditors.append((person, balance))
            elif balance < -0.01:
                debtors.append((person, -balance))
        
        # Sort creditors and debtors by amount (largest first)
        creditors.sort(key=lambda x: x[1], reverse=True)
        debtors.sort(key=lambda x: x[1], reverse=True)
        
        # Minimize transactions using greedy approach
        settlements = []
        i, j = 0, 0
        
        while i < len(creditors) and j < len(debtors):
            creditor, credit_amount = creditors[i]
            debtor, debt_amount = debtors[j]
            
            # Settlement amount is minimum of credit and debt
            settlement_amount = min(credit_amount, debt_amount)
            
            if settlement_amount > 0.01:  # Only add if meaningful amount
                settlements.append((debtor, creditor, round(settlement_amount, 2)))
            
            # Update amounts
            creditors[i] = (creditor, credit_amount - settlement_amount)
            debtors[j] = (debtor, debt_amount - settlement_amount)
            
            # Move to next creditor or debtor if current one is settled
            if creditors[i][1] <= 0.01:
                i += 1
            if debtors[j][1] <= 0.01:
                j += 1
        
        return settlements
    
    def add_person(self, name: str):
        """Add a person to the group"""
        if name and name not in st.session_state.people:
            st.session_state.people.append(name)
            return True
        return False
    
    def add_transaction(self, payer: str, amount: float, participants: List[str], label: str = ""):
        """Add a transaction"""
        if payer and amount > 0 and participants:
            # Use custom label if provided, otherwise use default description
            if label.strip():
                description = label.strip()
            else:
                description = f"{payer} paid ${amount:.2f} for {len(participants)} people"
            
            transaction = {
                'payer': payer,
                'amount': amount,
                'participants': participants,
                'description': description,
                'label': label.strip() if label.strip() else description
            }
            st.session_state.transactions.append(transaction)
            return True
        return False
    
    def delete_transaction(self, index: int):
        """Delete a transaction by index"""
        if 0 <= index < len(st.session_state.transactions):
            st.session_state.transactions.pop(index)
            return True
        return False
    
    def reset_all(self):
        """Reset all data"""
        st.session_state.people = []
        st.session_state.transactions = []
    
    def run(self):
        """Main Streamlit app"""
        st.set_page_config(page_title="GroupPay", page_icon="💰", layout="wide")
        
        st.title("💰 GroupPay - Smart Bill Splitting")
        st.markdown("Split expenses fairly with minimal transactions!")
        
        # Sidebar for controls
        with st.sidebar:
            st.header("🔧 Controls")
            
            # Reset button
            if st.button("🔄 Reset All", type="secondary"):
                self.reset_all()
                st.rerun()
            
            st.divider()
            
            # Add people section
            st.subheader("👥 Add People")
            new_person = st.text_input("Person's name", placeholder="Enter name...")
            if st.button("Add Person"):
                if self.add_person(new_person):
                    st.success(f"Added {new_person}!")
                    st.rerun()
                else:
                    st.error("Invalid name or person already exists!")
            
            # Show current people
            if st.session_state.people:
                st.write("**Current people:**")
                for person in st.session_state.people:
                    st.write(f"• {person}")
            
            st.divider()
            
            # Add transaction section
            st.subheader("💳 Add Transaction")
            if st.session_state.people:
                payer = st.selectbox("Who paid?", st.session_state.people)
                amount = st.number_input("Amount ($)", min_value=0.01, step=0.01, format="%.2f")
                transaction_label = st.text_input("Transaction label (optional)", placeholder="e.g., Dinner at Italian restaurant, Uber ride, Groceries...")
                participants = st.multiselect("Who participated?", st.session_state.people, default=st.session_state.people)
                
                if st.button("Add Transaction"):
                    if self.add_transaction(payer, amount, participants, transaction_label):
                        st.success("Transaction added!")
                        st.rerun()
                    else:
                        st.error("Invalid transaction!")
            else:
                st.info("Add people first to create transactions")
        
        # Main content area
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.header("📊 Current Transactions")
            if st.session_state.transactions:
                # Display transactions with delete buttons
                for i, transaction in enumerate(st.session_state.transactions):
                    with st.container():
                        col_info, col_delete = st.columns([4, 1])
                        
                        with col_info:
                            st.write(f"**{transaction['label']}**")
                            st.write(f"Payer: {transaction['payer']} | Amount: ${transaction['amount']:.2f} | Per person: ${transaction['amount']/len(transaction['participants']):.2f}")
                            st.write(f"Participants: {', '.join(transaction['participants'])}")
                        
                        with col_delete:
                            if st.button("🗑️", key=f"delete_{i}", help="Delete transaction", type="secondary"):
                                self.delete_transaction(i)
                                st.rerun()
                        
                        st.divider()
                
                # Show summary table
                transactions_df = pd.DataFrame([
                    {
                        'Description': t['label'],
                        'Payer': t['payer'],
                        'Amount': f"${t['amount']:.2f}",
                        'Participants': ', '.join(t['participants']),
                        'Per Person': f"${t['amount']/len(t['participants']):.2f}"
                    }
                    for t in st.session_state.transactions
                ])
                
                with st.expander("📋 View Summary Table"):
                    st.dataframe(transactions_df, use_container_width=True)
                
                # Show total spent
                total_spent = sum(t['amount'] for t in st.session_state.transactions)
                st.metric("Total Spent", f"${total_spent:.2f}")
            else:
                st.info("No transactions yet. Add some transactions to get started!")
        
        with col2:
            st.header("⚖️ Settlement Plan")
            if st.session_state.transactions:
                settlements = self.minimize_transactions()
                
                if settlements:
                    st.success(f"**Optimized to {len(settlements)} transaction(s):**")
                    
                    for debtor, creditor, amount in settlements:
                        st.write(f"💸 **{debtor}** owes **{creditor}** → **${amount:.2f}**")
                    
                    # Show savings
                    max_possible = len(st.session_state.people) * (len(st.session_state.people) - 1)
                    savings = max_possible - len(settlements) if max_possible > 0 else 0
                    if savings > 0:
                        st.info(f"🎉 Reduced from up to {max_possible} to {len(settlements)} transactions!")
                
                else:
                    st.success("🎉 Everyone is settled up! No transactions needed.")
            else:
                st.info("Add transactions to see settlement plan")
        
        # Show individual balances
        if st.session_state.transactions:
            st.header("👤 Individual Balances")
            
            # Calculate net balance for each person
            net_balance = defaultdict(float)
            for transaction in st.session_state.transactions:
                payer = transaction['payer']
                amount = transaction['amount']
                participants = transaction['participants']
                per_person = amount / len(participants)
                
                net_balance[payer] += amount
                for participant in participants:
                    net_balance[participant] -= per_person
            
            # Display balances
            balance_data = []
            for person in st.session_state.people:
                balance = net_balance.get(person, 0)
                status = "🟢 Owed" if balance > 0.01 else "🔴 Owes" if balance < -0.01 else "✅ Settled"
                balance_data.append({
                    'Person': person,
                    'Balance': f"${abs(balance):.2f}",
                    'Status': status
                })
            
            if balance_data:
                balance_df = pd.DataFrame(balance_data)
                st.dataframe(balance_df, use_container_width=True)

def main():
    app = GroupPayApp()
    app.run()

if __name__ == "__main__":
    main()
