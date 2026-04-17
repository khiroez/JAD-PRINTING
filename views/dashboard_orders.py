"""
JAD PRINTING SHOP - Dashboard & Orders Views
Full dashboard with dynamic KPIs and complete order CRUD with workflow.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta

from database import (
    get_session, get_orders, get_order, create_order,
    update_order_status, get_all_customers, get_all_products,
    get_all_methods, get_inventory
)
from models import ORDER_STATUSES, PAYMENT_STATUSES, PAYMENT_METHODS, Order
from utils import format_currency, get_status_color, get_payment_status_color, save_uploaded_file


# ═══════════════════════════════════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def show_dashboard():
    st.markdown("## Dashboard")
    st.caption("Business overview at a glance")

    with get_session() as session:
        all_orders = get_orders(session)
        low_stock = get_inventory(session, low_stock_only=True)

        # ── KPI Metrics ──
        total_orders = len(all_orders)
        active_orders = len([o for o in all_orders if o.status not in ('Completed', 'Cancelled')])
        completed_orders = len([o for o in all_orders if o.status == 'Completed'])
        total_revenue = sum(o.total_amount or 0 for o in all_orders if o.status == 'Completed')
        total_receivable = sum(o.balance for o in all_orders if o.status not in ('Cancelled',) and o.balance > 0)

        # This month's orders
        now = datetime.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        monthly_orders = [o for o in all_orders if o.created_at and o.created_at >= month_start]
        monthly_revenue = sum(o.total_amount or 0 for o in monthly_orders if o.status == 'Completed')

        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("Total Orders", total_orders)
        with col2:
            st.metric("Active Jobs", active_orders)
        with col3:
            st.metric("This Month", len(monthly_orders))
        with col4:
            st.metric("Revenue", format_currency(total_revenue))
        with col5:
            st.metric("Receivables", format_currency(total_receivable))

        st.divider()

        # ── Two-column layout ──
        left, right = st.columns([3, 2])

        with left:
            st.markdown("### Orders by Status")
            if all_orders:
                status_counts = {}
                for o in all_orders:
                    status_counts[o.status] = status_counts.get(o.status, 0) + 1

                fig = go.Figure(data=[go.Bar(
                    x=list(status_counts.keys()),
                    y=list(status_counts.values()),
                    marker_color=[get_status_color(s) for s in status_counts.keys()],
                    text=list(status_counts.values()),
                    textposition='auto'
                )])
                fig.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font_color='#FAFAFA',
                    height=350,
                    margin=dict(l=20, r=20, t=30, b=20),
                    xaxis_title="", yaxis_title="Count"
                )
                st.plotly_chart(fig, key="dash_status_chart")
            else:
                st.info("No orders yet. Create your first order!")

            # Recent orders
            st.markdown("### Recent Orders")
            recent = get_orders(session, limit=10)
            if recent:
                data = []
                for o in recent:
                    data.append({
                        "Order #": o.order_number,
                        "Customer": o.customer.name if o.customer else "Walk-in",
                        "Status": o.status,
                        "Total": format_currency(o.total_amount),
                        "Payment": o.payment_status,
                        "Date": o.created_at.strftime('%Y-%m-%d') if o.created_at else ""
                    })
                st.dataframe(pd.DataFrame(data), hide_index=True, width='stretch')
            else:
                st.info("No orders yet.")

        with right:
            # Pending jobs
            st.markdown("### Pending Jobs")
            pending = [o for o in all_orders if o.status in ('Received', 'Design Proof', 'Production', 'Finishing/QC')]
            if pending:
                for o in pending[:8]:
                    color = get_status_color(o.status)
                    rush_label = ' &bull; RUSH' if o.is_rush else ''
                    st.markdown(f"""
                    <div style='padding:10px; margin:5px 0; border-left:4px solid {color};
                                background:rgba(255,255,255,0.05); border-radius:4px;'>
                        <strong>{o.order_number}</strong> &mdash; {o.customer.name if o.customer else 'Walk-in'}<br/>
                        <span style='color:{color};'>&#9679; {o.status}</span>{rush_label}
                        <span style='float:right; color:#8B949E;'>{format_currency(o.total_amount)}</span>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.success("No pending jobs!")

            st.divider()

            # Low stock alerts
            st.markdown("### Low Stock Alerts")
            if low_stock:
                for item in low_stock[:8]:
                    pct = (item.quantity / item.reorder_level * 100) if item.reorder_level > 0 else 0
                    color = '#e74c3c' if pct < 50 else '#f39c12'
                    st.markdown(f"""
                    <div style='padding:8px; margin:4px 0; border-left:3px solid {color};
                                background:rgba(255,255,255,0.03); border-radius:4px; font-size:0.9rem;'>
                        <strong>{item.name}</strong><br/>
                        <span style='color:{color};'>{item.quantity} {item.unit}</span>
                        <span style='color:#8B949E;'> / reorder at {item.reorder_level}</span>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.success("All stock levels OK!")


# ═══════════════════════════════════════════════════════════════════════════
# ORDERS
# ═══════════════════════════════════════════════════════════════════════════

def show_orders():
    st.markdown("## Orders Management")
    st.caption("Create, track, and manage all customer orders")

    tab1, tab2, tab3 = st.tabs(["All Orders", "New Order", "Order Details"])

    # ── Tab 1: All Orders ──
    with tab1:
        with get_session() as session:
            # Filters
            col1, col2 = st.columns(2)
            with col1:
                status_filter = st.selectbox("Filter by Status", ["All"] + ORDER_STATUSES, key="ord_status_filter")
            with col2:
                customers = get_all_customers(session)
                cust_options = ["All"] + [c.name for c in customers]
                cust_filter = st.selectbox("Filter by Customer", cust_options, key="ord_cust_filter")

            status_val = None if status_filter == "All" else status_filter
            cust_val = None
            if cust_filter != "All":
                for c in customers:
                    if c.name == cust_filter:
                        cust_val = c.id
                        break

            orders = get_orders(session, status=status_val, customer_id=cust_val)

            if orders:
                for order in orders:
                    color = get_status_color(order.status)
                    pay_color = get_payment_status_color(order.payment_status)
                    rush_label = "  RUSH" if order.is_rush else ""
                    with st.expander(
                        f"{order.order_number} — {order.customer.name if order.customer else 'Walk-in'} "
                        f"| {order.status} | {format_currency(order.total_amount)}{rush_label}"
                    ):
                        c1, c2, c3 = st.columns(3)
                        with c1:
                            st.markdown(f"**Status:** <span style='color:{color}'>&#9679; {order.status}</span>",
                                        unsafe_allow_html=True)
                            st.write(f"**Priority:** {order.priority}")
                            if order.is_rush:
                                st.warning("Rush Job")
                        with c2:
                            st.markdown(f"**Payment:** <span style='color:{pay_color}'>&#9679; {order.payment_status}</span>",
                                        unsafe_allow_html=True)
                            st.write(f"**Paid:** {format_currency(order.amount_paid)} / {format_currency(order.total_amount)}")
                            st.write(f"**Balance:** {format_currency(order.balance)}")
                        with c3:
                            st.write(f"**Created:** {order.created_at.strftime('%Y-%m-%d %H:%M') if order.created_at else 'N/A'}")
                            if order.due_date:
                                days_left = (order.due_date - datetime.now().date()).days
                                due_color = '#e74c3c' if days_left < 1 else '#f39c12' if days_left < 3 else '#27ae60'
                                st.markdown(f"**Due:** <span style='color:{due_color}'>{order.due_date} ({days_left}d left)</span>",
                                            unsafe_allow_html=True)
                            if order.design_file:
                                st.write(f"**Design:** Uploaded")
                            st.write(f"**Proof Approved:** {'Yes' if order.proof_approved else 'No'}")

                        # Order items
                        if order.items:
                            items_data = []
                            for item in order.items:
                                items_data.append({
                                    "Product": item.product.name if item.product else "Custom",
                                    "Method": item.printing_method.name if item.printing_method else "N/A",
                                    "Description": item.description or "",
                                    "Qty": item.quantity,
                                    "Unit Price": format_currency(item.unit_price),
                                    "Subtotal": format_currency(item.subtotal),
                                })
                            st.dataframe(pd.DataFrame(items_data), width='stretch', hide_index=True)

                        if order.notes:
                            st.info(f"**Notes:** {order.notes}")

                        # Status update
                        if order.status not in ('Completed', 'Cancelled'):
                            st.divider()
                            st.markdown("**Update Order**")
                            uc1, uc2 = st.columns(2)
                            with uc1:
                                current_idx = ORDER_STATUSES.index(order.status) if order.status in ORDER_STATUSES else 0
                                available = ORDER_STATUSES[current_idx:]
                                new_status = st.selectbox("Move to Stage", available,
                                                          key=f"status_{order.id}")
                            with uc2:
                                status_notes = st.text_input("Stage Notes", key=f"notes_{order.id}")

                            # Proof approval toggle
                            proof_approved = st.checkbox("Proof Approved by Customer",
                                                         value=order.proof_approved,
                                                         key=f"proof_{order.id}")

                            bc1, bc2 = st.columns(2)
                            with bc1:
                                if st.button("Update Status", key=f"update_{order.id}",
                                             type="primary", width='stretch'):
                                    with get_session() as s2:
                                        update_order_status(s2, order.id, new_status, status_notes)
                                        # Update proof approval
                                        o = s2.query(Order).get(order.id)
                                        if o:
                                            o.proof_approved = proof_approved
                                    st.success(f"Status updated to {new_status}!")
                                    st.rerun()
                            with bc2:
                                if new_status == 'Completed':
                                    if st.button("Complete & Auto-Deduct Inventory", key=f"complete_{order.id}",
                                                 width='stretch'):
                                        with get_session() as s2:
                                            update_order_status(s2, order.id, 'Completed', status_notes)
                                            o = s2.query(Order).get(order.id)
                                            if o:
                                                o.proof_approved = proof_approved
                                        st.success("Order completed! Inventory auto-deduction ready.")
                                        st.rerun()

                        # Payment update
                        if order.payment_status != 'Fully Paid':
                            st.divider()
                            st.markdown("**Record Payment**")
                            pc1, pc2, pc3 = st.columns(3)
                            with pc1:
                                add_payment = st.number_input("Amount (PHP)", min_value=0.0,
                                                              step=100.0, key=f"pay_{order.id}")
                            with pc2:
                                pay_method = st.selectbox("Payment Method", PAYMENT_METHODS,
                                                          key=f"paymethod_{order.id}")
                            with pc3:
                                st.write("")
                                if st.button("Record Payment", key=f"recordpay_{order.id}",
                                             type="primary", width='stretch'):
                                    if add_payment > 0:
                                        with get_session() as s2:
                                            o = s2.query(Order).get(order.id)
                                            o.amount_paid = (o.amount_paid or 0) + add_payment
                                            o.payment_method = pay_method
                                            if o.amount_paid >= o.total_amount:
                                                o.payment_status = 'Fully Paid'
                                            elif o.amount_paid > 0:
                                                o.payment_status = 'Partially Paid'
                                        st.success(f"Payment of {format_currency(add_payment)} recorded!")
                                        st.rerun()

                        # Delete order
                        if order.status in ('Received', 'Cancelled'):
                            st.divider()
                            if st.button("Delete This Order", key=f"delete_{order.id}",
                                         type="secondary"):
                                with get_session() as s2:
                                    o = s2.query(Order).get(order.id)
                                    if o:
                                        s2.delete(o)
                                st.success("Order deleted!")
                                st.rerun()
            else:
                st.info("No orders found matching your filters.")

    # ── Tab 2: New Order ──
    with tab2:
        st.markdown("### Create New Order")
        with get_session() as session:
            customers = get_all_customers(session)
            products = get_all_products(session)
            methods = get_all_methods(session)
            inv_items = get_inventory(session)

        # Customer selection
        col1, col2 = st.columns(2)
        with col1:
            cust_names = ["Walk-in (No Customer)"] + [c.name for c in customers]
            selected_cust = st.selectbox("Customer", cust_names, key="new_ord_cust")
        with col2:
            priority = st.selectbox("Priority", ["Normal", "Rush"], key="new_ord_priority")

        col3, col4, col5 = st.columns(3)
        with col3:
            due_date = st.date_input("Due Date", value=datetime.now().date() + timedelta(days=3),
                                     key="new_ord_due")
        with col4:
            design_premium = st.number_input("Design Premium (PHP)", min_value=0.0,
                                             step=50.0, key="new_ord_design")
        with col5:
            rush_fee = st.number_input("Rush Fee (PHP)", min_value=0.0,
                                       step=50.0, key="new_ord_rush")

        discount = st.number_input("Discount (PHP)", min_value=0.0, step=50.0, key="new_ord_discount")
        notes = st.text_area("Order Notes", key="new_ord_notes")

        # Design file upload
        design_file = st.file_uploader("Upload Customer Design File (optional)",
                                        type=['png', 'jpg', 'jpeg', 'pdf', 'ai', 'psd'],
                                        key="new_ord_file")

        st.divider()
        st.markdown("#### Order Items")

        # Items management
        if 'new_order_items' not in st.session_state:
            st.session_state.new_order_items = []

        # Product-specific options lookup
        PRODUCT_SIZES = {
            "T-shirt Printing": ["S", "M", "L", "XL", "2XL", "3XL"],
            "Tarpaulins": ["2ft x 3ft", "3ft x 5ft", "4ft x 6ft", "4ft x 8ft", "5ft x 10ft", "Custom Size"],
            "Photo Printing": ["2R (2.5x3.5)", "3R (3.5x5)", "4R (4x6)", "5R (5x7)", "8R (8x10)", "A4", "A3"],
            "Business Cards": ["Standard (3.5x2 in)", "Square (2.5x2.5 in)"],
            "Stickers": ["A4 Sheet", "A5 Sheet", "3in Circle", "Custom Size"],
            "Flyers & Brochures": ["A4", "A5", "Letter (8.5x11)", "Legal (8.5x14)"],
            "PVC ID Cards": ["Standard CR80"],
            "Invitations": ["5x7 in", "4x6 in", "A5"],
            "Lamination": ["A4", "A3", "ID Size", "Custom"],
            "Document Printing & Scanning": ["A4", "Legal", "Letter", "A3"],
        }
        PRODUCT_COLORS = {
            "T-shirt Printing": ["White", "Black", "Navy Blue", "Red", "Maroon", "Gray", "Yellow", "Green", "Royal Blue"],
            "ID Lanyards": ["Blue", "Black", "Red", "White", "Green", "Yellow"],
        }
        PRODUCT_PAPER_TYPES = {
            "Photo Printing": ["Glossy", "Matte", "Satin/Luster"],
            "Business Cards": ["Glossy", "Matte", "Textured/Linen"],
            "Stickers": ["Glossy", "Matte", "Transparent", "Vinyl"],
            "Flyers & Brochures": ["Glossy", "Matte", "Newsprint"],
            "Invitations": ["Glossy", "Matte", "Textured/Linen", "Metallic"],
            "Document Printing & Scanning": ["Bond Paper", "Glossy", "Matte"],
            "Lamination": ["Glossy", "Matte"],
        }

        # Add item form
        ic1, ic2 = st.columns(2)
        with ic1:
            prod_names = [p.name for p in products]
            sel_product = st.selectbox("Product / Service", prod_names, key="item_product")
        with ic2:
            method_names = [m.name for m in methods]
            sel_method = st.selectbox("Printing Method", method_names, key="item_method")

        # Show product-specific options
        spec_size = None
        spec_color = None
        spec_paper = None

        opt_cols = st.columns(3)
        if sel_product in PRODUCT_SIZES:
            with opt_cols[0]:
                spec_size = st.selectbox("Size / Canvas", PRODUCT_SIZES[sel_product], key="item_size")
                if spec_size == "Custom Size":
                    spec_size = st.text_input("Enter custom size (e.g. 3ft x 4ft)", key="item_custom_size")
        if sel_product in PRODUCT_COLORS:
            with opt_cols[1]:
                spec_color = st.selectbox("Color", PRODUCT_COLORS[sel_product], key="item_color")
        if sel_product in PRODUCT_PAPER_TYPES:
            with opt_cols[2]:
                spec_paper = st.selectbox("Paper / Material Type", PRODUCT_PAPER_TYPES[sel_product], key="item_paper")

        # Inventory item to deduct (optional - links order to stock)
        inv_labels = ["None (no inventory deduction)"] + [f"{i.name} ({i.quantity} {i.unit})" for i in inv_items]
        sel_inv_item = st.selectbox("Link to Inventory Item (auto-deducts on completion)",
                                    inv_labels, key="item_inv")

        ic3, ic4 = st.columns(2)
        with ic3:
            item_qty = st.number_input("Quantity", min_value=1, value=1, key="item_qty")
        with ic4:
            item_price = st.number_input("Unit Price (PHP)", min_value=0.0,
                                          step=10.0, key="item_price")
        item_desc = st.text_input("Additional Notes", key="item_desc")

        if st.button("Add Item to Order", width='stretch', key="add_item_btn"):
            prod_id = None
            method_id = None
            inv_item_id = None
            for p in products:
                if p.name == sel_product:
                    prod_id = p.id
                    break
            for m in methods:
                if m.name == sel_method:
                    method_id = m.id
                    break
            # Get linked inventory item id
            inv_idx = inv_labels.index(sel_inv_item) - 1  # -1 because first is 'None'
            if inv_idx >= 0:
                inv_item_id = inv_items[inv_idx].id

            # Build description from product + options
            desc_parts = [sel_product]
            if spec_size:
                desc_parts.append(spec_size)
            if spec_color:
                desc_parts.append(spec_color)
            if spec_paper:
                desc_parts.append(spec_paper)
            if item_desc:
                desc_parts.append(item_desc)
            full_desc = " — ".join(desc_parts)

            st.session_state.new_order_items.append({
                'product_id': prod_id,
                'product_name': sel_product,
                'printing_method_id': method_id,
                'method_name': sel_method,
                'inventory_item_id': inv_item_id,
                'inv_name': sel_inv_item if inv_item_id else 'None',
                'quantity': item_qty,
                'unit_price': item_price,
                'description': full_desc,
            })
            st.rerun()

        # Show current items
        if st.session_state.new_order_items:
            items_df = pd.DataFrame([{
                "#": i + 1,
                "Product": it['product_name'],
                "Method": it['method_name'],
                "Qty": it['quantity'],
                "Unit Price": format_currency(it['unit_price']),
                "Subtotal": format_currency(it['quantity'] * it['unit_price']),
            } for i, it in enumerate(st.session_state.new_order_items)])
            st.dataframe(items_df, width='stretch', hide_index=True)

            items_total = sum(it['quantity'] * it['unit_price'] for it in st.session_state.new_order_items)
            grand_total = items_total + design_premium + rush_fee - discount

            tc1, tc2, tc3, tc4 = st.columns(4)
            with tc1:
                st.metric("Items Total", format_currency(items_total))
            with tc2:
                st.metric("Extras", format_currency(design_premium + rush_fee))
            with tc3:
                st.metric("Discount", f"-{format_currency(discount)}")
            with tc4:
                st.metric("Grand Total", format_currency(grand_total))

            # Remove last item button
            rc1, rc2 = st.columns(2)
            with rc1:
                if st.button("Remove Last Item", key="remove_last"):
                    st.session_state.new_order_items.pop()
                    st.rerun()
            with rc2:
                if st.button("Clear All Items", key="clear_items"):
                    st.session_state.new_order_items = []
                    st.rerun()

        st.divider()

        if st.button("Create Order", type="primary", width='stretch', key="create_order_btn"):
            if not st.session_state.new_order_items:
                st.error("Please add at least one item!")
            else:
                # Find customer id
                cust_id = None
                if selected_cust != "Walk-in (No Customer)":
                    for c in customers:
                        if c.name == selected_cust:
                            cust_id = c.id
                            break

                # Save design file
                design_path = None
                if design_file:
                    design_path = save_uploaded_file(design_file, 'designs')

                with get_session() as session:
                    order = create_order(
                        session,
                        customer_id=cust_id,
                        items_data=st.session_state.new_order_items,
                        priority='Rush' if priority == 'Rush' else 'Normal',
                        is_rush=(priority == 'Rush'),
                        rush_fee=rush_fee,
                        design_premium=design_premium,
                        discount=discount,
                        notes=notes,
                        due_date=due_date,
                        design_file=design_path,
                    )
                    order_num = order.order_number

                st.session_state.new_order_items = []
                st.success(f"Order **{order_num}** created successfully!")
                st.rerun()

    # ── Tab 3: Order Details ──
    with tab3:
        st.markdown("### Order Details")
        with get_session() as session:
            orders = get_orders(session)
            if orders:
                order_nums = [f"{o.order_number} — {o.customer.name if o.customer else 'Walk-in'}" for o in orders]
                selected_idx = st.selectbox("Select Order", range(len(order_nums)),
                                            format_func=lambda i: order_nums[i],
                                            key="detail_order")

                order = get_order(session, orders[selected_idx].id)

                if order:
                    st.divider()
                    st.markdown(f"### Order: {order.order_number}")

                    c1, c2, c3, c4 = st.columns(4)
                    with c1:
                        color = get_status_color(order.status)
                        st.markdown(f"**Status:** <span style='color:{color}'>&#9679; {order.status}</span>",
                                    unsafe_allow_html=True)
                    with c2:
                        pay_color = get_payment_status_color(order.payment_status)
                        st.markdown(f"**Payment:** <span style='color:{pay_color}'>&#9679; {order.payment_status}</span>",
                                    unsafe_allow_html=True)
                    with c3:
                        st.write(f"**Customer:** {order.customer.name if order.customer else 'Walk-in'}")
                    with c4:
                        st.write(f"**Total:** {format_currency(order.total_amount)}")

                    # Detailed info
                    d1, d2 = st.columns(2)
                    with d1:
                        st.write(f"**Priority:** {order.priority}")
                        st.write(f"**Rush Job:** {'Yes' if order.is_rush else 'No'}")
                        st.write(f"**Proof Approved:** {'Yes' if order.proof_approved else 'No'}")
                    with d2:
                        st.write(f"**Due Date:** {order.due_date or 'Not set'}")
                        st.write(f"**Created:** {order.created_at.strftime('%Y-%m-%d %H:%M') if order.created_at else 'N/A'}")
                        if order.completed_at:
                            st.write(f"**Completed:** {order.completed_at.strftime('%Y-%m-%d %H:%M')}")

                    # Items
                    if order.items:
                        st.markdown("#### Items")
                        for item in order.items:
                            st.write(f"- **{item.product.name if item.product else 'Custom'}** "
                                     f"({item.printing_method.name if item.printing_method else 'N/A'}) — "
                                     f"{item.quantity} x {format_currency(item.unit_price)} = "
                                     f"{format_currency(item.subtotal)}")

                    # Financials
                    st.markdown("#### Financials")
                    fc1, fc2, fc3, fc4 = st.columns(4)
                    with fc1:
                        st.metric("Total", format_currency(order.total_amount))
                    with fc2:
                        st.metric("Paid", format_currency(order.amount_paid))
                    with fc3:
                        st.metric("Balance", format_currency(order.balance))
                    with fc4:
                        st.metric("Discount", format_currency(order.discount))

                    if order.notes:
                        st.info(f"**Notes:** {order.notes}")

                    # Production timeline
                    if order.production_stages:
                        st.markdown("#### Production Timeline")
                        for stage in order.production_stages:
                            icon = "done" if stage.completed_at else "pending"
                            started = stage.started_at.strftime('%m/%d %H:%M') if stage.started_at else ''
                            completed = stage.completed_at.strftime('%m/%d %H:%M') if stage.completed_at else 'In progress'
                            st.write(f"**{stage.stage}** — Started: {started} | {completed}")
                            if stage.notes:
                                st.caption(f"Notes: {stage.notes}")
            else:
                st.info("No orders found.")
