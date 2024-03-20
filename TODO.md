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

- [x] TODO: Later create a method to fetch WE objects from DB based on collection type. Something like: fetch_model_as_schema('we-tgi-dns-compulife.com.pk', db, Node, TaskGraphInstance)
- [x] Create `schema_to_db_obj()` so when saving the schema allows for setting Node/Link properties and _meta properties (specially node_type) properly.
  - [x] Use in we code.
- [ ] Data migration or command for creating workflow-executor related node types in DB.
- [x] May be convert the db utils functions to SchemaTranslator? For easier calling?
- [x] Setup celery and then update Workflow manager line 340
- [x] Time for test cases
  - [x] Schema translation
  - [ ] We components
- [ ] JS test cases using vitest
- [x] See if we really need the `user_graph` attribute for nodes/links or if it can be removed.
- [ ] Support search and save layout as an alternate to user graphs.
  - [ ] Allow starting the search with a node and expand to n depth.
  - [ ] Allow saving the layout similar to user graph layout. But in this case the node can belong to another user graph or not belong to any user graph.
  - [ ] Allow loading up a saved layout.

- [ ] Workflow executor should be separate package
  - [ ] Should contain separate collections and relations like before (instead of just Node and Link documents)
- [ ] GDE would just allow to display graph based on whatever collections are present in the DB
  - [ ] We will still have the general node and link collections for quick graphs
  - [ ] Node types would have corresponding collections in the DB
  - [ ] Extra config about node types will be stored in the node_types table.

- [ ] User graphs to be replaced by layouts that just store what nodes/edges were displayed and their positions.
- [ ] GDE would use generic AQL based traversal of data (without using graph) so all linked data can be displayed without having to update the graph definition for new collections
  - [ ] This means passing the list of collections to the traversal query which would be generated based on collections present in the DB.
