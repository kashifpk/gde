# TODO

- [x] Node details page (separate window) should show more node details
  - [x] Item query API
  - [x] Detail page can work with node key too instead of just inter-window communication
  - [ ] and configurable "n" linkages ( by default expand by 1 - immediate links)
- [x] Node data display reusable component for GDEDetail and other places.
  - [x] Option to display links
  - [x] Link direction indicator and textual description (bajwa initiated rco)
  - [ ] Option to "expand" (get links and display them)
- [ ] When updating nodes/edges don't set derived/calculated fields. Like label if it's not present and is fetched from node_type etc then on update it should not be set as a value on the node unless the user actually sets it.
- [ ] Start implementing RCO graph.
- [ ] Node types management interface
- [ ] Export and Import Graph (dumps and loads as JSON)
- [ ] Ability to use external sources (databases) for graph data.
  - [ ] Layout and display config stays in GDE database but actual data is fetched from external data source.
  - [ ] Initially can support arango and relational (PostgreSQL, etc) data sources.
  - [ ] Will probably need to implement database adapters for fetching data
    - [ ] Get linked data
    - [ ] Ability to expand a record (fetch linked records)
- [ ] Content type display components (image, location/map, event, etc) - Would be based on field content type
  - [ ] Allow custom fields (location, ip, domain, etc)

- [ ] Node content type and field type are same (A domain can be a node or a field within a node)
- [x] Workflow Executor integration into GDE
  - [x] Steps and transitions can be node types
  - [x] Instead of arango models, they can become just pydantic models for verification etc. May be that won't be needed if we do dynamic validation of node types
- [x] Support for getting fields specification from fields_schema in NodeType.
  - [x] Use above for WE node types
  - [x] Update API
  - [ ] If NodeType.fields_schema is set then use it validate node_type data/dict.
- [ ] Schema for Graph/Task input, output and config objects.
  - [ ] Also support for empty template of these in UI

- [x] Create a method to fetch WE objects from DB based on collection type. Something like: fetch_model_as_schema('we-tgi-dns-compulife.com.pk', db, Node, TaskGraphInstance)
- [x] Create `schema_to_db_obj()` so when saving the schema allows for setting Node/Link properties and _meta properties (specially node_type) properly.
  - [x] Use in we code.

- [x] May be convert the db utils functions to SchemaTranslator? For easier calling?
- [x] Setup celery and then update Workflow manager line 340
- [x] Time for test cases
  - [x] Schema translation
  - [ ] We components
- [x] JS test cases using vitest
- [x] See if we really need the `user_graph` attribute for nodes/links or if it can be removed.


- [x] Workflow executor should be separate package
  - [x] Should contain separate collections and relations like before (instead of just Node and Link documents)
- [x] GDE would just allow to display graph based on whatever collections are present in the DB
  - [x] We will still have the general node and link collections for quick graphs
  - [x] Extra config about node types will be stored in the node_types table.
- [x] Figure out how to handle node _meta info

- [ ] User graphs to be replaced by layouts that just store what nodes/edges were displayed and their positions.
- [ ] GDE would use generic AQL based traversal of data (without using graph) so all linked data can be displayed without having to update the graph definition for new collections
  - [ ] This means passing the list of collections to the traversal query which would be generated based on collections present in the DB.

- [ ] Item should be added, updated and deleted via items API.
  - [ ] Support for creating items without specifying key
  - [x] Make API calls immediately after the action in node manager and not on graph save.
  - [x] When deleting nodes delete associated edges too. When using anonymous graphs, we need to do it manually.

- [ ] Support search and save layout as an alternate to user graphs.
  - [ ] Within layouts only store node ids and their position. All extra data should be stored separtely at the frontend.
  - [ ] Allow starting the search with a node and expand to n depth.
  - [ ] Allow saving the layout similar to user graph layout. But in this case the node can belong to another user graph or not belong to any user graph.
  - [ ] Allow loading up a saved layout.

- [x] On click highlight the clicked node/edge and set is a selected so operations like remove from graph (del) and remove from graph and DB (shift+del) can be performed on the node.

- [ ] Data migration or command for creating workflow-executor related node types in DB.
- [x] Node type usage for node display
- [ ] Only allow extra info if `allow_extra_fields` is true for node type or collection config
- [x] Extra info when updating a node displays fields that were added based on collection or node type config. These are already displayed in their controls so should not be displayed in extra info.
- [x] Bug: When updating node the data in extra_info is not updated when sending data to server.
- [x] Collection config usage for node display
- [x] Collection selection drop down
  - [x] Show only vertices or edges depending on the mode of node editor.
- [x] Collection config for nodes collection for additional node_type field.
- [x] Fix additional fields display when node type is selected (if collection is nodes or links)
- [x] Use Vuetify controls in Field and Data Editor components to avoid css clashes
- [ ] Update fields data to remove fields from previous collectin/node type if collection/node type is changed. If user selects a collection like "nodes" and then selects another collection, fieldsData still contains the node_type field that comes from collection config for nodes.