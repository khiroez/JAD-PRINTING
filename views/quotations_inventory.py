"""
JAD PRINTING SHOP - Quotations & Inventory Views
Manual quote builder with PDF generation and full inventory management.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

from database import (
    get_session, get_all_customers, get_quotations, get_quotation,
    create_quotation, get_inventory, get_inventory_categories,
    add_inventory_item, record_stock_transaction, get_all_products
)
from models import QUOTE_STATUSES, Quotation, InventoryItem
from utils import format_currency, generate_quotation_pdf


# ═══════════════════════════════════════════════════════════════════════════
# QUOTATIONS
# ═══════════════════════════════════════════════════════════════════════════

def show_quotations():
    st.markdown("## Quotations")
    st.caption("Create and manage customer quotations with PDF export")

    tab1, tab2, tab3 = st.tabs(["All Quotations", "New Quotation", "Download PDF"])

    # ── Tab 1: All Quotations ──
    with tab1:
        with get_session() as session:
            col1, col2 = st.columns(2)
            with col1:
                status_filter = st.selectbox("Filter by Status", ["All"] + QUOTE_STATUSES, key="qt_filter")
            with col2:
                st.write("")

            status_val = None if status_filter == "All" else status_filter
            quotes = get_quotations(session, status=status_val)

            if quotes:
                for q in quotes:
                    with st.expander(
                        f"{q.quote_number} — {q.customer.name if q.customer else 'Walk-in'} "
                        f"| {q.status} | {format_currency(q.total_amount)}"
                        f"{'  RUSH' if q.is_rush else ''}"
                    ):
                        c1, c2, c3 = st.columns(3)
                        with c1:
                            st.write(f"**Quote #:** {q.quote_number}")
                            st.write(f"**Status:** {q.status}")
                        with c2:
                            st.write(f"**Customer:** {q.customer.name if q.customer else 'Walk-in'}")
                            st.write(f"**Valid Until:** {q.valid_until if q.valid_until else 'N/A'}")
                        with c3:
                            st.write(f"**Total:** {format_currency(q.total_amount)}")
                            st.write(f"**Created:** {q.created_at.strftime('%Y-%m-%d') if q.created_at else 'N/A'}")
                            if q.is_rush:
                                st.warning("Rush Job")

                        # Items table
                        if q.items:
                            items_data = [{
                                "#": i + 1,
                                "Description": item.description,
                                "Qty": item.quantity,
                                "Unit Price": format_currency(item.unit_price),
                                "Subtotal": format_currency(item.subtotal),
                            } for i, item in enumerate(q.items)]
                            st.dataframe(pd.DataFrame(items_data), width='stretch', hide_index=True)

                        if q.design_premium and q.design_premium > 0:
                            st.write(f"**Design Premium:** {format_currency(q.design_premium)}")
                        if q.bulk_discount and q.bulk_discount > 0:
                            st.write(f"**Bulk Discount:** -{format_currency(q.bulk_discount)}")
                        if q.notes:
                            st.info(f"**Notes:** {q.notes}")

                        # Actions — status update and convert only, NO PDF here
                        ac1, ac2 = st.columns(2)
                        with ac1:
                            new_status = st.selectbox("Update Status", QUOTE_STATUSES,
                                                      index=QUOTE_STATUSES.index(q.status) if q.status in QUOTE_STATUSES else 0,
                                                      key=f"qs_{q.id}")
                            if st.button("Update Status", key=f"qupdate_{q.id}",
                                         width='stretch'):
                                with get_session() as s2:
                                    qt = s2.query(Quotation).get(q.id)
                                    qt.status = new_status
                                st.success(f"Status updated to {new_status}!")
                                st.rerun()

                        with ac2:
                            if q.status == 'Accepted':
                                if st.button("Convert to Order", key=f"qconvert_{q.id}",
                                             type="primary", width='stretch'):
                                    st.info("Go to Orders > New Order to create an order based on this quotation.")
            else:
                st.info("No quotations found.")

    # ── Tab 2: New Quotation ──
    with tab2:
        st.markdown("### Create New Quotation")

        with get_session() as session:
            customers = get_all_customers(session)
            products = get_all_products(session)

        col1, col2 = st.columns(2)
        with col1:
            cust_names = ["Walk-in (No Customer)"] + [c.name for c in customers]
            selected_cust = st.selectbox("Customer", cust_names, key="qt_cust")
        with col2:
            valid_days = st.number_input("Valid for (days)", min_value=1, value=15, key="qt_valid")

        col3, col4 = st.columns(2)
        with col3:
            qt_design = st.number_input("Design Premium (PHP)", min_value=0.0, step=50.0, key="qt_design")
        with col4:
            qt_discount = st.number_input("Bulk Discount (PHP)", min_value=0.0, step=50.0, key="qt_discount")

        qt_notes = st.text_area("Notes / Special Instructions", key="qt_notes")
        qt_rush = st.checkbox("Rush Job", key="qt_rush")

        st.divider()
        st.markdown("#### Quotation Items")

        if 'qt_items' not in st.session_state:
            st.session_state.qt_items = []

        # Add item - select from products or type custom
        item_mode = st.radio("Item Type", ["Select from Products", "Custom Item"],
                             horizontal=True, key="qt_item_mode")

        if item_mode == "Select from Products":
            ic1, ic2, ic3 = st.columns(3)
            with ic1:
                prod_names = [p.name for p in products]
                qt_item_desc = st.selectbox("Product / Service", prod_names, key="qt_item_prod")
            with ic2:
                qt_item_qty = st.number_input("Qty", min_value=1, value=1, key="qt_item_qty")
            with ic3:
                qt_item_price = st.number_input("Unit Price (PHP)", min_value=0.0, step=10.0, key="qt_item_price")
            qt_item_notes = st.text_input("Item Notes (optional)", key="qt_item_notes_prod")
        else:
            ic1, ic2, ic3 = st.columns(3)
            with ic1:
                qt_item_desc = st.text_input("Item Description", key="qt_item_desc_custom")
            with ic2:
                qt_item_qty = st.number_input("Qty", min_value=1, value=1, key="qt_item_qty_custom")
            with ic3:
                qt_item_price = st.number_input("Unit Price (PHP)", min_value=0.0, step=10.0, key="qt_item_price_custom")
            qt_item_notes = st.text_input("Item Notes (optional)", key="qt_item_notes_custom")

        if st.button("Add Item to Quote", key="qt_add_item", width='stretch'):
            if qt_item_desc:
                st.session_state.qt_items.append({
                    'description': qt_item_desc,
                    'quantity': qt_item_qty,
                    'unit_price': qt_item_price,
                    'notes': qt_item_notes or '',
                })
                st.rerun()
            else:
                st.warning("Please enter an item description or select a product.")

        if st.session_state.qt_items:
            df = pd.DataFrame([{
                "#": i + 1,
                "Description": it['description'],
                "Qty": it['quantity'],
                "Unit Price": format_currency(it['unit_price']),
                "Subtotal": format_currency(it['quantity'] * it['unit_price']),
                "Notes": it.get('notes', ''),
            } for i, it in enumerate(st.session_state.qt_items)])
            st.dataframe(df, width='stretch', hide_index=True)

            items_total = sum(it['quantity'] * it['unit_price'] for it in st.session_state.qt_items)
            grand_total = items_total + qt_design - qt_discount

            tc1, tc2, tc3, tc4 = st.columns(4)
            with tc1:
                st.metric("Items Total", format_currency(items_total))
            with tc2:
                st.metric("Design Premium", format_currency(qt_design))
            with tc3:
                st.metric("Discount", f"-{format_currency(qt_discount)}")
            with tc4:
                st.metric("Grand Total", format_currency(grand_total))

            rc1, rc2 = st.columns(2)
            with rc1:
                if st.button("Remove Last Item", key="qt_remove_last"):
                    st.session_state.qt_items.pop()
                    st.rerun()
            with rc2:
                if st.button("Clear All Items", key="qt_clear"):
                    st.session_state.qt_items = []
                    st.rerun()

        st.divider()

        if st.button("Create Quotation", type="primary", width='stretch', key="qt_submit"):
            if not st.session_state.qt_items:
                st.error("Please add at least one item!")
            else:
                cust_id = None
                if selected_cust != "Walk-in (No Customer)":
                    for c in customers:
                        if c.name == selected_cust:
                            cust_id = c.id
                            break

                with get_session() as session:
                    quote = create_quotation(
                        session,
                        customer_id=cust_id,
                        items_data=st.session_state.qt_items,
                        valid_until=datetime.now().date() + timedelta(days=valid_days),
                        design_premium=qt_design,
                        bulk_discount=qt_discount,
                        notes=qt_notes,
                        is_rush=qt_rush,
                    )
                    qnum = quote.quote_number

                st.session_state.qt_items = []
                st.success(f"Quotation **{qnum}** created!")
                st.rerun()

    # ── Tab 3: Download PDF ──
    with tab3:
        st.markdown("### Download Quotation as PDF")
        st.caption("Select a quotation and generate a downloadable PDF")

        with get_session() as session:
            all_quotes = get_quotations(session)
            if all_quotes:
                q_labels = [f"{q.quote_number} — {q.customer.name if q.customer else 'Walk-in'} ({format_currency(q.total_amount)})" for q in all_quotes]
                sel_idx = st.selectbox("Select Quotation", range(len(q_labels)),
                                       format_func=lambda i: q_labels[i],
                                       key="pdf_quote_sel")
                sel_q = all_quotes[sel_idx]

                st.divider()
                st.write(f"**Quote #:** {sel_q.quote_number}")
                st.write(f"**Customer:** {sel_q.customer.name if sel_q.customer else 'Walk-in'}")
                st.write(f"**Total:** {format_currency(sel_q.total_amount)}")
                st.write(f"**Status:** {sel_q.status}")

                if st.button("Generate PDF", type="primary", width='stretch', key="gen_pdf_btn"):
                    pdf_bytes = generate_quotation_pdf(sel_q, sel_q.items, sel_q.customer)
                    st.session_state['qt_pdf_data'] = pdf_bytes
                    st.session_state['qt_pdf_name'] = f"{sel_q.quote_number}.pdf"
                    st.success("PDF generated! Click Download below.")

                if 'qt_pdf_data' in st.session_state:
                    st.download_button(
                        "Download PDF File",
                        data=st.session_state['qt_pdf_data'],
                        file_name=st.session_state.get('qt_pdf_name', 'quotation.pdf'),
                        mime="application/pdf",
                        key="qt_pdf_download",
                        width='stretch'
                    )
            else:
                st.info("No quotations found. Create one first.")

def show_inventory():
    st.markdown("## Inventory Management")
    st.caption("Track materials, supplies, and stock levels")

    tab1, tab2, tab3 = st.tabs(["Stock Levels", "Add New Item", "Stock In / Out"])

    # ── Tab 1: Stock Levels ──
    with tab1:
        with get_session() as session:
            col1, col2 = st.columns(2)
            with col1:
                categories = get_inventory_categories(session)
                cat_filter = st.selectbox("Category", ["All"] + categories, key="inv_cat")
            with col2:
                low_only = st.checkbox("Show Low Stock Only", key="inv_low")

            cat_val = None if cat_filter == "All" else cat_filter
            items = get_inventory(session, category=cat_val, low_stock_only=low_only)

            if items:
                # Summary metrics
                total_value = sum(item.quantity * item.cost_per_unit for item in items)
                low_count = len([i for i in items if i.is_low_stock])

                mc1, mc2, mc3 = st.columns(3)
                with mc1:
                    st.metric("Total Items", len(items))
                with mc2:
                    st.metric("Total Value", format_currency(total_value))
                with mc3:
                    st.metric("Low Stock Items", low_count)

                st.divider()

                data = []
                for item in items:
                    status = "LOW STOCK" if item.is_low_stock else "OK"
                    data.append({
                        "Name": item.name,
                        "Category": item.category,
                        "Stock": f"{item.quantity} {item.unit}",
                        "Reorder Level": f"{item.reorder_level} {item.unit}",
                        "Cost/Unit": format_currency(item.cost_per_unit),
                        "Total Value": format_currency(item.quantity * item.cost_per_unit),
                        "Status": status,
                    })
                st.dataframe(pd.DataFrame(data), width='stretch', hide_index=True)

                # Edit inventory items
                st.divider()
                st.markdown("#### Edit Stock Item")
                item_names = [f"{i.name} ({i.quantity} {i.unit})" for i in items]
                sel_edit = st.selectbox("Select Item to Edit", range(len(item_names)),
                                        format_func=lambda i: item_names[i],
                                        key="inv_edit_sel")
                sel_item = items[sel_edit]

                ec1, ec2, ec3 = st.columns(3)
                with ec1:
                    edit_reorder = st.number_input("Reorder Level", value=float(sel_item.reorder_level),
                                                    min_value=0.0, step=1.0, key="inv_edit_reorder")
                with ec2:
                    edit_cost = st.number_input("Cost Per Unit (PHP)", value=float(sel_item.cost_per_unit),
                                                min_value=0.0, step=1.0, key="inv_edit_cost")
                with ec3:
                    edit_supplier = st.text_input("Supplier", value=sel_item.supplier or "",
                                                   key="inv_edit_supplier")

                if st.button("Save Changes", key="inv_edit_save", type="primary",
                             width='stretch'):
                    with get_session() as s2:
                        item_obj = s2.query(InventoryItem).get(sel_item.id)
                        if item_obj:
                            item_obj.reorder_level = edit_reorder
                            item_obj.cost_per_unit = edit_cost
                            item_obj.supplier = edit_supplier
                    st.success("Item updated!")
                    st.rerun()

                st.divider()
                with st.expander("Delete Item"):
                    st.warning(f"Are you sure you want to delete **{sel_item.name}**? This cannot be undone.")
                    if st.button("Delete This Item", key="inv_delete_btn", type="primary"):
                        with get_session() as s2:
                            item_obj = s2.query(InventoryItem).get(sel_item.id)
                            if item_obj:
                                s2.delete(item_obj)
                        st.success(f"Item {sel_item.name} deleted!")
                        st.rerun()
            else:
                st.info("No inventory items found.")

    # ── Tab 2: Add Item ──
    with tab2:
        st.markdown("### Add New Inventory Item")

        col1, col2 = st.columns(2)
        with col1:
            inv_name = st.text_input("Item Name", key="inv_name")
            with get_session() as session:
                categories = get_inventory_categories(session)
            cat_options = categories + ["New Category"]
            inv_cat = st.selectbox("Category", cat_options, key="inv_cat_sel")
            if inv_cat == "New Category":
                inv_cat = st.text_input("Enter New Category Name", key="inv_new_cat")
        with col2:
            inv_unit = st.selectbox("Unit", ["pcs", "sheets", "meters", "rolls", "ml", "liters",
                                              "ream", "spools", "kg"], key="inv_unit")
            inv_qty = st.number_input("Initial Quantity", min_value=0.0, step=1.0, key="inv_qty")
            inv_reorder = st.number_input("Reorder Level", min_value=0.0, step=1.0, key="inv_reorder")

        inv_cost = st.number_input("Cost Per Unit (PHP)", min_value=0.0, step=1.0, key="inv_cost")
        inv_supplier = st.text_input("Supplier (optional)", key="inv_supplier")
        inv_notes = st.text_area("Notes (optional)", key="inv_item_notes")

        if st.button("Add Item", type="primary", width='stretch', key="inv_submit"):
            if not inv_name:
                st.error("Please enter an item name!")
            elif not inv_cat:
                st.error("Please select or enter a category!")
            else:
                with get_session() as session:
                    add_inventory_item(
                        session,
                        name=inv_name,
                        category=inv_cat,
                        unit=inv_unit,
                        quantity=inv_qty,
                        reorder_level=inv_reorder,
                        cost_per_unit=inv_cost,
                        supplier=inv_supplier,
                        notes=inv_notes,
                    )
                st.success(f"**{inv_name}** added to inventory!")
                st.rerun()

    # ── Tab 3: Stock In/Out ──
    with tab3:
        st.markdown("### Record Stock Transaction")
        st.caption("Add or remove stock quantities")

        with get_session() as session:
            items = get_inventory(session)
            if items:
                col1, col2 = st.columns(2)
                with col1:
                    item_names = [f"{i.name} ({i.quantity} {i.unit})" for i in items]
                    sel_idx = st.selectbox("Select Item", range(len(item_names)),
                                           format_func=lambda i: item_names[i],
                                           key="txn_item")
                    sel_item_id = items[sel_idx].id
                with col2:
                    txn_type = st.selectbox("Transaction Type",
                                            ["Stock IN (add stock)", "Stock OUT (remove stock)"],
                                            key="txn_type")

                col3, col4 = st.columns(2)
                with col3:
                    txn_qty = st.number_input("Quantity", min_value=0.1, step=1.0, key="txn_qty")
                with col4:
                    txn_notes = st.text_input("Notes / Reason", key="txn_notes")

                txn_type_val = "IN" if "IN" in txn_type else "OUT"

                if st.button("Record Transaction", type="primary",
                             width='stretch', key="txn_submit"):
                    with get_session() as s2:
                        record_stock_transaction(s2, sel_item_id, txn_type_val, txn_qty, notes=txn_notes)
                    action = "added to" if txn_type_val == "IN" else "removed from"
                    st.success(f"{txn_qty} {action} stock!")
                    st.rerun()

                # Recent transactions
                st.divider()
                st.markdown("#### Recent Transactions")
                from models import InventoryTransaction
                with get_session() as session:
                    from sqlalchemy.orm import joinedload
                    txns = session.query(InventoryTransaction).options(
                        joinedload(InventoryTransaction.item)
                    ).order_by(InventoryTransaction.created_at.desc()).limit(20).all()
                    if txns:
                        txn_data = [{
                            "Date": t.created_at.strftime('%Y-%m-%d %H:%M') if t.created_at else "",
                            "Item": t.item.name if t.item else "Unknown",
                            "Type": t.transaction_type,
                            "Qty": t.quantity,
                            "Notes": t.notes or "",
                        } for t in txns]
                        st.dataframe(pd.DataFrame(txn_data), width='stretch', hide_index=True)
                    else:
                        st.info("No transactions recorded yet.")
            else:
                st.info("No inventory items. Add items first.")
