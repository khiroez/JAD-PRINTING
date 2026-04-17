"""
JAD PRINTING SHOP - Reports View
All 6 reports with Plotly charts, tables, and CSV/Excel export.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import io

from database import (
    get_session, get_orders, get_inventory, get_all_customers,
    get_all_products
)
from models import ORDER_STATUSES
from utils import format_currency, get_status_color


def show_reports():
    st.markdown("## Reports & Analytics")
    st.caption("Business insights, trends, and data exports")

    with get_session() as session:
        all_orders = get_orders(session)
        inventory = get_inventory(session)
        customers = get_all_customers(session)

    if not all_orders:
        st.info("No data yet. Create some orders to see reports!")
        return

    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
        "Sales by Product", "Inventory Levels", "Profitability",
        "Outstanding Receivables", "Turnaround Time", "Monthly Trends",
        "Export Data"
    ])

    # ── Tab 1: Sales by Product/Service ──
    with tab1:
        st.markdown("### Sales by Product / Service")

        # Date range
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("From", value=datetime.now().date() - timedelta(days=90),
                                       key="rep_sales_start")
        with col2:
            end_date = st.date_input("To", value=datetime.now().date(), key="rep_sales_end")

        completed = [o for o in all_orders if o.status == 'Completed'
                     and o.created_at and start_date <= o.created_at.date() <= end_date]

        # Revenue by product
        product_revenue = {}
        product_qty = {}
        for o in completed:
            for item in o.items:
                pname = item.product.name if item.product else "Custom"
                product_revenue[pname] = product_revenue.get(pname, 0) + (item.subtotal or 0)
                product_qty[pname] = product_qty.get(pname, 0) + item.quantity

        if product_revenue:
            sorted_products = sorted(product_revenue.items(), key=lambda x: x[1], reverse=True)

            c1, c2 = st.columns(2)
            with c1:
                fig = go.Figure(data=[go.Bar(
                    x=[p[1] for p in sorted_products[:10]],
                    y=[p[0] for p in sorted_products[:10]],
                    orientation='h',
                    marker_color='#FF6B35',
                    text=[format_currency(p[1]) for p in sorted_products[:10]],
                    textposition='auto'
                )])
                fig.update_layout(
                    title="Revenue by Product",
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font_color='#FAFAFA',
                    height=400,
                    margin=dict(l=20, r=20, t=40, b=20),
                    yaxis=dict(autorange="reversed")
                )
                st.plotly_chart(fig, key="sales_by_product_bar")

            with c2:
                fig2 = go.Figure(data=[go.Pie(
                    labels=[p[0] for p in sorted_products],
                    values=[p[1] for p in sorted_products],
                    hole=0.4
                )])
                fig2.update_layout(
                    title="Revenue Distribution",
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font_color='#FAFAFA',
                    height=400,
                    margin=dict(l=20, r=20, t=40, b=20),
                )
                st.plotly_chart(fig2, key="sales_by_product_pie")

            # Summary table
            st.markdown("#### Detailed Breakdown")
            df = pd.DataFrame([{
                "Product": p[0],
                "Revenue": format_currency(p[1]),
                "Units Sold": product_qty.get(p[0], 0),
                "Avg Price": format_currency(p[1] / product_qty.get(p[0], 1)),
            } for p in sorted_products])
            st.dataframe(df, width='stretch', hide_index=True)

            total_rev = sum(p[1] for p in sorted_products)
            st.metric("Total Revenue (Period)", format_currency(total_rev))
        else:
            st.info("No completed orders in this date range.")

    # ── Tab 2: Inventory Levels ──
    with tab2:
        st.markdown("### Inventory Levels")

        if inventory:
            # Stock value by category
            cat_value = {}
            cat_items = {}
            for item in inventory:
                cat_value[item.category] = cat_value.get(item.category, 0) + (item.quantity * item.cost_per_unit)
                cat_items[item.category] = cat_items.get(item.category, 0) + 1

            fig = go.Figure(data=[go.Bar(
                x=list(cat_value.keys()),
                y=list(cat_value.values()),
                marker_color='#3498db',
                text=[format_currency(v) for v in cat_value.values()],
                textposition='auto'
            )])
            fig.update_layout(
                title="Stock Value by Category",
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font_color='#FAFAFA',
                height=350,
                margin=dict(l=20, r=20, t=40, b=20),
            )
            st.plotly_chart(fig, key="inv_value_chart")

            # Low stock items
            low_stock = [i for i in inventory if i.is_low_stock]
            if low_stock:
                st.markdown("#### Low Stock Items")
                low_data = [{
                    "Item": i.name,
                    "Category": i.category,
                    "Current": f"{i.quantity} {i.unit}",
                    "Reorder Level": f"{i.reorder_level} {i.unit}",
                    "Value": format_currency(i.quantity * i.cost_per_unit),
                } for i in low_stock]
                st.dataframe(pd.DataFrame(low_data), width='stretch', hide_index=True)

            # Summary
            total_value = sum(i.quantity * i.cost_per_unit for i in inventory)
            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                st.metric("Total Items", len(inventory))
            with mc2:
                st.metric("Total Inventory Value", format_currency(total_value))
            with mc3:
                st.metric("Low Stock Alerts", len(low_stock) if low_stock else 0)
        else:
            st.info("No inventory data.")

    # ── Tab 3: Profitability ──
    with tab3:
        st.markdown("### Profitability Analysis")

        completed = [o for o in all_orders if o.status == 'Completed']
        if completed:
            total_revenue = sum(o.total_amount or 0 for o in completed)
            total_collected = sum(o.amount_paid or 0 for o in completed)
            total_discount = sum(o.discount or 0 for o in completed)
            total_rush_fees = sum(o.rush_fee or 0 for o in completed)
            total_design_fees = sum(o.design_premium or 0 for o in completed)

            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                st.metric("Total Revenue", format_currency(total_revenue))
                st.metric("Total Collected", format_currency(total_collected))
            with mc2:
                st.metric("Rush Fees Earned", format_currency(total_rush_fees))
                st.metric("Design Fees Earned", format_currency(total_design_fees))
            with mc3:
                st.metric("Discounts Given", format_currency(total_discount))
                st.metric("Completed Orders", len(completed))

            # Monthly profit trend
            monthly = {}
            for o in completed:
                if o.completed_at:
                    key = o.completed_at.strftime('%Y-%m')
                elif o.created_at:
                    key = o.created_at.strftime('%Y-%m')
                else:
                    continue
                monthly[key] = monthly.get(key, 0) + (o.total_amount or 0)

            if monthly:
                sorted_months = sorted(monthly.items())
                fig = go.Figure(data=[go.Scatter(
                    x=[m[0] for m in sorted_months],
                    y=[m[1] for m in sorted_months],
                    mode='lines+markers+text',
                    line=dict(color='#2ecc71', width=3),
                    marker=dict(size=10),
                    text=[format_currency(m[1]) for m in sorted_months],
                    textposition='top center',
                    fill='tozeroy',
                    fillcolor='rgba(46,204,113,0.1)'
                )])
                fig.update_layout(
                    title="Monthly Revenue Trend",
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font_color='#FAFAFA',
                    height=350,
                    margin=dict(l=20, r=20, t=40, b=20),
                )
                st.plotly_chart(fig, key="profit_trend_chart")
        else:
            st.info("No completed orders yet.")

    # ── Tab 4: Outstanding Receivables ──
    with tab4:
        st.markdown("### Outstanding Receivables")

        receivables = [o for o in all_orders if o.balance > 0 and o.status != 'Cancelled']
        if receivables:
            total_receivable = sum(o.balance for o in receivables)

            st.metric("Total Outstanding", format_currency(total_receivable))

            # By customer
            cust_receivable = {}
            for o in receivables:
                cname = o.customer.name if o.customer else "Walk-in"
                cust_receivable[cname] = cust_receivable.get(cname, 0) + o.balance

            if cust_receivable:
                fig = go.Figure(data=[go.Bar(
                    x=list(cust_receivable.keys()),
                    y=list(cust_receivable.values()),
                    marker_color='#e74c3c',
                    text=[format_currency(v) for v in cust_receivable.values()],
                    textposition='auto'
                )])
                fig.update_layout(
                    title="Receivables by Customer",
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font_color='#FAFAFA',
                    height=350,
                    margin=dict(l=20, r=20, t=40, b=20),
                )
                st.plotly_chart(fig, key="receivables_chart")

            # Detail table
            recv_data = [{
                "Order": o.order_number,
                "Customer": o.customer.name if o.customer else "Walk-in",
                "Total": format_currency(o.total_amount),
                "Paid": format_currency(o.amount_paid),
                "Balance": format_currency(o.balance),
                "Status": o.payment_status,
                "Order Status": o.status,
                "Date": o.created_at.strftime('%Y-%m-%d') if o.created_at else "",
            } for o in receivables]
            st.dataframe(pd.DataFrame(recv_data), width='stretch', hide_index=True)
        else:
            st.success("No outstanding receivables!")

    # ── Tab 5: Turnaround Time ──
    with tab5:
        st.markdown("### Job Turnaround Time")

        completed = [o for o in all_orders if o.status == 'Completed' and o.created_at and o.completed_at]
        if completed:
            turnaround_data = []
            for o in completed:
                days = (o.completed_at - o.created_at).total_seconds() / 86400
                turnaround_data.append({
                    "order": o.order_number,
                    "customer": o.customer.name if o.customer else "Walk-in",
                    "days": round(days, 1),
                    "rush": o.is_rush,
                    "created": o.created_at,
                })

            avg_days = sum(t['days'] for t in turnaround_data) / len(turnaround_data)
            rush_orders = [t for t in turnaround_data if t['rush']]
            normal_orders = [t for t in turnaround_data if not t['rush']]
            avg_rush = sum(t['days'] for t in rush_orders) / len(rush_orders) if rush_orders else 0
            avg_normal = sum(t['days'] for t in normal_orders) / len(normal_orders) if normal_orders else 0

            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                st.metric("Average Turnaround", f"{avg_days:.1f} days")
            with mc2:
                st.metric("Normal Orders Avg", f"{avg_normal:.1f} days")
            with mc3:
                st.metric("Rush Orders Avg", f"{avg_rush:.1f} days")

            # Chart
            fig = go.Figure(data=[go.Bar(
                x=[t['order'] for t in turnaround_data[-20:]],
                y=[t['days'] for t in turnaround_data[-20:]],
                marker_color=['#e74c3c' if t['rush'] else '#3498db' for t in turnaround_data[-20:]],
                text=[f"{t['days']}d" for t in turnaround_data[-20:]],
                textposition='auto'
            )])
            fig.update_layout(
                title="Turnaround Time (Recent Orders)",
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font_color='#FAFAFA',
                height=350,
                margin=dict(l=20, r=20, t=40, b=20),
                xaxis_title="Order", yaxis_title="Days"
            )
            st.plotly_chart(fig, key="turnaround_chart")

            # Table
            df = pd.DataFrame([{
                "Order": t['order'],
                "Customer": t['customer'],
                "Turnaround": f"{t['days']} days",
                "Rush": "Yes" if t['rush'] else "No",
            } for t in turnaround_data])
            st.dataframe(df, width='stretch', hide_index=True)
        else:
            st.info("No completed orders with turnaround data yet.")

    # ── Tab 6: Monthly Trends ──
    with tab6:
        st.markdown("### Monthly Order Trends")

        monthly_orders = {}
        monthly_revenue = {}
        for o in all_orders:
            if o.created_at:
                key = o.created_at.strftime('%Y-%m')
                monthly_orders[key] = monthly_orders.get(key, 0) + 1
                if o.status == 'Completed':
                    monthly_revenue[key] = monthly_revenue.get(key, 0) + (o.total_amount or 0)

        if monthly_orders:
            sorted_months = sorted(monthly_orders.keys())

            # Orders trend
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=sorted_months,
                y=[monthly_orders.get(m, 0) for m in sorted_months],
                mode='lines+markers',
                name='Orders',
                line=dict(color='#FF6B35', width=3),
                marker=dict(size=8),
            ))
            fig.update_layout(
                title="Monthly Orders",
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font_color='#FAFAFA',
                height=350,
                margin=dict(l=20, r=20, t=40, b=20),
            )
            st.plotly_chart(fig, key="monthly_orders_chart")

            # Revenue trend
            if monthly_revenue:
                fig2 = go.Figure()
                fig2.add_trace(go.Bar(
                    x=sorted_months,
                    y=[monthly_revenue.get(m, 0) for m in sorted_months],
                    name='Revenue',
                    marker_color='#2ecc71',
                    text=[format_currency(monthly_revenue.get(m, 0)) for m in sorted_months],
                    textposition='auto'
                ))
                fig2.update_layout(
                    title="Monthly Revenue",
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font_color='#FAFAFA',
                    height=350,
                    margin=dict(l=20, r=20, t=40, b=20),
                )
                st.plotly_chart(fig2, key="monthly_revenue_chart")

            # Status breakdown
            st.markdown("#### Orders by Status")
            status_data = {}
            for o in all_orders:
                status_data[o.status] = status_data.get(o.status, 0) + 1

            fig3 = go.Figure(data=[go.Pie(
                labels=list(status_data.keys()),
                values=list(status_data.values()),
                marker_colors=[get_status_color(s) for s in status_data.keys()],
                hole=0.4
            )])
            fig3.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font_color='#FAFAFA',
                height=350,
                margin=dict(l=20, r=20, t=30, b=20),
            )
            st.plotly_chart(fig3, key="status_pie_chart")
        else:
            st.info("No order data for trends.")

    # ── Tab 7: Export Data ──
    with tab7:
        st.markdown("### Export Data")

        export_type = st.selectbox("Select Data to Export", [
            "All Orders", "Completed Orders", "Inventory", "Customers",
            "Outstanding Receivables"
        ], key="export_type")

        if st.button("Generate Export", type="primary",
                     width='stretch', key="export_btn"):
            data = []
            if export_type == "All Orders":
                data = [{
                    "Order #": o.order_number,
                    "Customer": o.customer.name if o.customer else "Walk-in",
                    "Status": o.status,
                    "Payment": o.payment_status,
                    "Total": o.total_amount or 0,
                    "Paid": o.amount_paid or 0,
                    "Balance": o.balance,
                    "Rush": "Yes" if o.is_rush else "No",
                    "Created": o.created_at.strftime('%Y-%m-%d') if o.created_at else "",
                } for o in all_orders]
            elif export_type == "Completed Orders":
                completed = [o for o in all_orders if o.status == 'Completed']
                data = [{
                    "Order #": o.order_number,
                    "Customer": o.customer.name if o.customer else "Walk-in",
                    "Total": o.total_amount or 0,
                    "Paid": o.amount_paid or 0,
                    "Completed": o.completed_at.strftime('%Y-%m-%d') if o.completed_at else "",
                } for o in completed]
            elif export_type == "Inventory":
                data = [{
                    "Item": i.name,
                    "Category": i.category,
                    "Quantity": i.quantity,
                    "Unit": i.unit,
                    "Reorder Level": i.reorder_level,
                    "Cost/Unit": i.cost_per_unit,
                    "Total Value": i.quantity * i.cost_per_unit,
                    "Status": "LOW" if i.is_low_stock else "OK",
                } for i in inventory]
            elif export_type == "Customers":
                data = [{
                    "Name": c.name,
                    "Phone": c.phone or "",
                    "Email": c.email or "",
                    "GCash": c.gcash_number or "",
                    "Address": c.address or "",
                    "Total Orders": len(c.orders) if c.orders else 0,
                } for c in customers]
            elif export_type == "Outstanding Receivables":
                recv = [o for o in all_orders if o.balance > 0 and o.status != 'Cancelled']
                data = [{
                    "Order #": o.order_number,
                    "Customer": o.customer.name if o.customer else "Walk-in",
                    "Total": o.total_amount or 0,
                    "Paid": o.amount_paid or 0,
                    "Balance": o.balance,
                    "Status": o.payment_status,
                } for o in recv]

            if data:
                df = pd.DataFrame(data)
                st.dataframe(df, width='stretch', hide_index=True)

                # CSV
                csv_data = df.to_csv(index=False)
                st.download_button(
                    "Download CSV",
                    data=csv_data,
                    file_name=f"jad_{export_type.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    key="csv_download",
                    width='stretch'
                )

                # Excel
                try:
                    excel_buffer = io.BytesIO()
                    df.to_excel(excel_buffer, index=False, engine='openpyxl')
                    excel_buffer.seek(0)
                    st.download_button(
                        "Download Excel",
                        data=excel_buffer.getvalue(),
                        file_name=f"jad_{export_type.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="excel_download",
                        width='stretch'
                    )
                except Exception:
                    pass
            else:
                st.warning("No data to export.")
