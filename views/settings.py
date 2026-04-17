"""
JAD PRINTING SHOP - Settings View
Manage products, printing methods, and system configuration.
"""

import streamlit as st
import pandas as pd

from database import (
    get_session, get_all_products, get_all_methods
)
from models import Product, PrintingMethod


def show_settings():
    st.markdown("## Settings")
    st.caption("Manage products, printing methods, and system configuration")

    tab1, tab2, tab3 = st.tabs(["Products & Services", "Printing Methods", "System Info"])

    # ── Tab 1: Products & Services ──
    with tab1:
        st.markdown("### Products & Services")
        st.caption("These are the products/services you offer to customers")

        with get_session() as session:
            products = get_all_products(session, active_only=False)

        if products:
            data = [{
                "Name": p.name,
                "Category": p.category or "",
                "Description": p.description or "",
                "Active": "Yes" if p.is_active else "No",
            } for p in products]
            st.dataframe(pd.DataFrame(data), width='stretch', hide_index=True)

        st.divider()
        st.markdown("#### Add New Product / Service")

        col1, col2 = st.columns(2)
        with col1:
            new_prod_name = st.text_input("Product Name", key="set_prod_name")
            categories = list(set(p.category for p in products if p.category)) if products else []
            cat_options = categories + ["New Category"]
            new_prod_cat = st.selectbox("Category", cat_options, key="set_prod_cat")
            if new_prod_cat == "New Category":
                new_prod_cat = st.text_input("Enter Category", key="set_prod_new_cat")
        with col2:
            new_prod_desc = st.text_area("Description", key="set_prod_desc")

        if st.button("Add Product", type="primary", width='stretch',
                     key="set_add_prod"):
            if not new_prod_name:
                st.error("Product name is required!")
            else:
                with get_session() as session:
                    session.add(Product(
                        name=new_prod_name,
                        category=new_prod_cat,
                        description=new_prod_desc,
                    ))
                st.success(f"Product **{new_prod_name}** added!")
                st.rerun()

        # Toggle active/inactive
        if products:
            st.divider()
            st.markdown("#### Enable / Disable Products")
            prod_names = [p.name for p in products]
            sel_prod = st.selectbox("Select Product", prod_names, key="set_toggle_prod")
            sel_prod_obj = None
            for p in products:
                if p.name == sel_prod:
                    sel_prod_obj = p
                    break

            if sel_prod_obj:
                current_state = "Active" if sel_prod_obj.is_active else "Inactive"
                st.write(f"Current Status: **{current_state}**")
                new_active = st.checkbox("Active", value=sel_prod_obj.is_active,
                                         key="set_prod_active_toggle")
                if st.button("Save", key="set_save_prod_toggle", width='stretch'):
                    with get_session() as session:
                        p = session.query(Product).get(sel_prod_obj.id)
                        if p:
                            p.is_active = new_active
                    st.success("Product updated!")
                    st.rerun()

    # ── Tab 2: Printing Methods ──
    with tab2:
        st.markdown("### Printing Methods")
        st.caption("Manage available printing methods")

        with get_session() as session:
            methods = get_all_methods(session, active_only=False)

        if methods:
            data = [{
                "Name": m.name,
                "Description": m.description or "",
                "Active": "Yes" if m.is_active else "No",
            } for m in methods]
            st.dataframe(pd.DataFrame(data), width='stretch', hide_index=True)

        st.divider()
        st.markdown("#### Add New Printing Method")

        col1, col2 = st.columns(2)
        with col1:
            new_method_name = st.text_input("Method Name", key="set_method_name")
        with col2:
            new_method_desc = st.text_input("Description", key="set_method_desc")

        if st.button("Add Method", type="primary", width='stretch',
                     key="set_add_method"):
            if not new_method_name:
                st.error("Method name is required!")
            else:
                with get_session() as session:
                    session.add(PrintingMethod(
                        name=new_method_name,
                        description=new_method_desc,
                    ))
                st.success(f"Method **{new_method_name}** added!")
                st.rerun()

        # Toggle active/inactive
        if methods:
            st.divider()
            st.markdown("#### Enable / Disable Methods")
            method_names = [m.name for m in methods]
            sel_method = st.selectbox("Select Method", method_names, key="set_toggle_method")
            sel_method_obj = None
            for m in methods:
                if m.name == sel_method:
                    sel_method_obj = m
                    break

            if sel_method_obj:
                current_state = "Active" if sel_method_obj.is_active else "Inactive"
                st.write(f"Current Status: **{current_state}**")
                new_active = st.checkbox("Active", value=sel_method_obj.is_active,
                                         key="set_method_active_toggle")
                if st.button("Save", key="set_save_method_toggle", width='stretch'):
                    with get_session() as session:
                        m = session.query(PrintingMethod).get(sel_method_obj.id)
                        if m:
                            m.is_active = new_active
                    st.success("Method updated!")
                    st.rerun()

    # ── Tab 3: System Info ──
    with tab3:
        st.markdown("### System Information")

        st.markdown("""
        **JAD PRINTING SHOP Management System**

        - **Version:** 1.0.0
        - **Framework:** Streamlit + SQLAlchemy + SQLite
        - **Database:** Local SQLite (jad_printing.db)
        - **Developer:** Built for JAD PRINTING SHOP

        ---

        **Business Details:**
        - Shop Name: JAD PRINTING SHOP
        - Years Operating: 14 (Est. 2012)
        - Operator: Single Owner
        - Average Orders: 50-100 per month

        **Products / Services:**
        T-shirt Printing, ID Lanyards, PVC ID Cards, Business Cards,
        Invitations, Souvenirs & Giveaways, Photo Printing, Stickers,
        Flyers & Brochures, Tarpaulins, Graphic Design & Layout,
        Image Restoration, Lamination, Document Printing & Scanning

        **Printing Methods:**
        Screen Printing, Sublimation, Heat Press, Embroidery,
        Digital Printing, Others

        ---

        **Email / SMS Configuration:**
        Email and SMS features require SMTP / API configuration.
        Currently using placeholder logging mode.
        Contact your developer to enable live email/SMS sending.
        """)

        # Database reset option
        st.divider()
        st.markdown("#### Danger Zone")
        st.warning("These actions cannot be undone!")

        if st.button("Clear All Notifications", key="clear_notifs"):
            from models import Notification
            with get_session() as session:
                session.query(Notification).delete()
            st.success("All notifications cleared!")
            st.rerun()
